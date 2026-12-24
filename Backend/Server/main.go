package main

import (
	"context"
	"fmt"
	"crypto/tls"
	"strings"
	"flag"
	"log"
	"net"
	"net/http"
	"os"
	"os/signal"
	"sync"
	"syscall"
	"time"

	"ffnova/backend/protocol"
	"ffnova/backend/server/gateway"
	"ffnova/backend/server/lobby"
	"ffnova/backend/server/matchmaking"
	"ffnova/backend/server/session"

	"github.com/gorilla/websocket"
	"google.golang.org/protobuf/proto"
)

var (
	addr       = flag.String("addr", "127.0.0.1:7777", "raw TCP game address")
	wsAddr     = flag.String("ws-addr", "127.0.0.1:7778", "WebSocket diagnostic address")
	tlsCert    = flag.String("tls-cert", "", "TLS certificate file")
	tlsKey     = flag.String("tls-key", "", "TLS key file")
	debug      = flag.Bool("debug", false, "enable debug logging")
)

const (
	ProtocolVersion = 1
	ServerID = "ffnova-1.62.2-server"
	HeartbeatInterval = 15 * time.Second
	ClientTimeout = 45 * time.Second
)

var upgrader = websocket.Upgrader{
	ReadBufferSize: 1024,
	WriteBufferSize: 1024,
}

type Server struct {
	mu sync.RWMutex
	sessions map[string]*session.Session
	lobbies *lobby.Manager
	matchmaking *matchmaking.Manager
	gateway *gateway.Gateway
	shutdownChan chan struct{}
	wg sync.WaitGroup
	tcpListener net.Listener
	httpServer *http.Server
}

func NewServer() *Server {
	s := &Server{
		sessions: make(map[string]*session.Session),
		lobbies: lobby.NewManager(),
		matchmaking: matchmaking.NewManager(),
		gateway: gateway.NewGateway(),
		shutdownChan: make(chan struct{}),
	}
	s.gateway.SetLobbyManager(s.lobbies)
	s.gateway.SetMatchmakingManager(s.matchmaking)
	s.lobbies.SetGateway(s.gateway)
	s.matchmaking.SetLobbyManager(s.lobbies)
	s.matchmaking.SetGateway(s.gateway)
	return s
}


// validateListenerSecurity prevents accidentally exposing the test backend over
// plaintext TCP/HTTP. Loopback is allowed for local development; non-loopback
// listeners require a certificate and key.
func validateListenerSecurity(address, certPath, keyPath string) error {
	if (certPath == "") != (keyPath == "") {
		return fmt.Errorf("both -tls-cert and -tls-key must be provided together")
	}
	host, _, err := net.SplitHostPort(address)
	if err != nil {
		return fmt.Errorf("invalid listener address %q: %w", address, err)
	}
	public := host == "" || strings.EqualFold(host, "0.0.0.0") || host == "::"
	if strings.EqualFold(host, "localhost") {
		public = false
	} else if ip := net.ParseIP(host); ip != nil {
		public = !ip.IsLoopback()
	} else if host != "" {
		// Hostnames are treated as public unless they are explicitly localhost.
		public = true
	}
	if public && certPath == "" {
		return fmt.Errorf("refusing public listener %q without TLS; provide -tls-cert and -tls-key", address)
	}
	return nil
}

func (s *Server) Run() error {
	if err := validateListenerSecurity(*addr, *tlsCert, *tlsKey); err != nil {
		return fmt.Errorf("game TCP listener security check: %w", err)
	}
	if err := validateListenerSecurity(*wsAddr, *tlsCert, *tlsKey); err != nil {
		return fmt.Errorf("WebSocket diagnostic listener security check: %w", err)
	}
	listener, err := net.Listen("tcp", *addr)
	if err != nil {
		return fmt.Errorf("listen for game TCP on %s: %w", *addr, err)
	}
	if *tlsCert != "" {
		certificate, err := tls.LoadX509KeyPair(*tlsCert, *tlsKey)
		if err != nil {
			_ = listener.Close()
			return fmt.Errorf("load TCP TLS certificate: %w", err)
		}
		listener = tls.NewListener(listener, &tls.Config{
			Certificates: []tls.Certificate{certificate},
			MinVersion: tls.VersionTLS12,
		})
	}
	s.tcpListener = listener

	mux := http.NewServeMux()
	mux.HandleFunc("/ws", s.handleWebSocket)
	mux.HandleFunc("/health", func(w http.ResponseWriter, r *http.Request) {
		w.WriteHeader(http.StatusOK)
		_, _ = w.Write([]byte("OK"))
	})
	s.httpServer = &http.Server{
		Addr: *wsAddr,
		Handler: mux,
		ReadTimeout: 30 * time.Second,
		WriteTimeout: 30 * time.Second,
	}

	s.wg.Add(3)
	go s.cleanupLoop()
	go s.matchmakingLoop()
	go s.acceptTCP(listener)

	go func() {
		var err error
		if *tlsCert != "" {
			log.Printf("Starting WebSocket diagnostics on HTTPS %s", *wsAddr)
			err = s.httpServer.ListenAndServeTLS(*tlsCert, *tlsKey)
		} else {
			log.Printf("Starting WebSocket diagnostics on HTTP %s", *wsAddr)
			err = s.httpServer.ListenAndServe()
		}
		if err != nil && err != http.ErrServerClosed {
			log.Printf("WebSocket diagnostics server error: %v", err)
		}
	}()

	log.Printf("FFNOVA 1.62.2 TCP server listening on %s", *addr)
	log.Printf("Protocol version: %d; server ID: %s", ProtocolVersion, ServerID)
	sigChan := make(chan os.Signal, 1)
	signal.Notify(sigChan, syscall.SIGINT, syscall.SIGTERM)
	<-sigChan
	signal.Stop(sigChan)

	log.Println("Shutting down...")
	close(s.shutdownChan)
	_ = listener.Close()

	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	if err := s.httpServer.Shutdown(ctx); err != nil {
		log.Printf("HTTP shutdown: %v", err)
	}

	s.mu.RLock()
	active := make([]*session.Session, 0, len(s.sessions))
	for _, sess := range s.sessions {
		active = append(active, sess)
	}
	s.mu.RUnlock()
	for _, sess := range active {
		sess.Close()
	}

	s.wg.Wait()
	log.Println("Server stopped")
	return nil
}

func (s *Server) acceptTCP(listener net.Listener) {
	defer s.wg.Done()
	for {
		conn, err := listener.Accept()
		if err != nil {
			select {
			case <-s.shutdownChan:
				return
			default:
				log.Printf("TCP accept error: %v", err)
				continue
			}
		}
		s.startSession(session.NewTCPSession(conn, s.gateway))
	}
}

func (s *Server) handleWebSocket(w http.ResponseWriter, r *http.Request) {
	conn, err := upgrader.Upgrade(w, r, nil)
	if err != nil {
		log.Printf("WebSocket upgrade failed: %v", err)
		return
	}
	s.startSession(session.NewSession(conn, s.gateway))
}

func (s *Server) startSession(sess *session.Session) {
	s.addSession(sess)
	s.wg.Add(1)
	go func() {
		defer s.wg.Done()
		sess.Run()
		s.removeSession(sess.ID())
	}()
}

func (s *Server) addSession(sess *session.Session) {
	s.mu.Lock()
	defer s.mu.Unlock()
	s.sessions[sess.ID()] = sess
	if *debug {
		log.Printf("Session added: %s (total: %d)", sess.ID(), len(s.sessions))
	}
}

func (s *Server) removeSession(id string) {
	s.mu.Lock()
	defer s.mu.Unlock()
	delete(s.sessions, id)
	if *debug {
		log.Printf("Session removed: %s (total: %d)", id, len(s.sessions))
	}
}

func (s *Server) getSession(id string) (*session.Session, bool) {
	s.mu.RLock()
	defer s.mu.RUnlock()
	sess, ok := s.sessions[id]
	return sess, ok
}

func (s *Server) broadcast(msg protocol.MessageId, pb proto.Message) {
	s.mu.RLock()
	defer s.mu.RUnlock()
	for _, sess := range s.sessions {
		sess.Send(msg, pb)
	}
}

func (s *Server) cleanupLoop() {
	defer s.wg.Done()
	ticker := time.NewTicker(30 * time.Second)
	defer ticker.Stop()
	for {
		select {
		case <-s.shutdownChan:
			return
		case <-ticker.C:
			s.cleanupStaleSessions()
		}
	}
}

func (s *Server) cleanupStaleSessions() {
	s.mu.Lock()
	defer s.mu.Unlock()
	now := time.Now()
	for id, sess := range s.sessions {
		if now.Sub(sess.LastActivity()) > ClientTimeout {
			log.Printf("Removing stale session: %s", id)
			sess.Close()
			delete(s.sessions, id)
		}
	}
}

func (s *Server) matchmakingLoop() {
	defer s.wg.Done()
	ticker := time.NewTicker(time.Second)
	defer ticker.Stop()
	for {
		select {
		case <-s.shutdownChan:
			return
		case <-ticker.C:
			s.matchmaking.ProcessQueue()
		}
	}
}

func main() {
	flag.Parse()
	if *debug {
		log.SetFlags(log.LstdFlags | log.Lshortfile)
	}
	server := NewServer()
	if err := server.Run(); err != nil {
		log.Fatalf("Server failed: %v", err)
	}
}
