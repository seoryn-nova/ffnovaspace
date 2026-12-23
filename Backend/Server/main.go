package main

import (
	"context"
	"flag"
	"log"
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
	addr        = flag.String("addr", ":7777", "server address")
	tlsCert     = flag.String("tls-cert", "", "TLS certificate file")
	tlsKey      = flag.String("tls-key", "", "TLS key file")
	debug       = flag.Bool("debug", false, "enable debug logging")
)

const (
	ProtocolVersion = 1
	ServerID        = "ffnova-1.62.2-server"
	HeartbeatInterval = 15 * time.Second
	ClientTimeout   = 45 * time.Second
)

var upgrader = websocket.Upgrader{
	CheckOrigin: func(r *http.Request) bool { return true },
	ReadBufferSize:  1024,
	WriteBufferSize: 1024,
}

type Server struct {
	mu            sync.RWMutex
	sessions      map[string]*session.Session
	lobbies       *lobby.Manager
	matchmaking   *matchmaking.Manager
	gateway       *gateway.Gateway
	shutdownChan  chan struct{}
	wg            sync.WaitGroup
}

func NewServer() *Server {
	s := &Server{
		sessions:     make(map[string]*session.Session),
		lobbies:      lobby.NewManager(),
		matchmaking:  matchmaking.NewManager(),
		gateway:      gateway.NewGateway(),
		shutdownChan: make(chan struct{}),
	}

	s.gateway.SetLobbyManager(s.lobbies)
	s.gateway.SetMatchmakingManager(s.matchmaking)
	s.matchmaking.SetLobbyManager(s.lobbies)

	return s
}

func (s *Server) Run() error {
	// HTTP handler for WebSocket upgrades
	http.HandleFunc("/ws", s.handleWebSocket)

	// Health check
	http.HandleFunc("/health", func(w http.ResponseWriter, r *http.Request) {
		w.WriteHeader(http.StatusOK)
		w.Write([]byte("OK"))
	})

	server := &http.Server{
		Addr:         *addr,
		ReadTimeout:  30 * time.Second,
		WriteTimeout: 30 * time.Second,
	}

	// Start cleanup goroutine
	s.wg.Add(1)
	go s.cleanupLoop()

	// Start matchmaking loop
	s.wg.Add(1)
	go s.matchmakingLoop()

	// Start server
	go func() {
		var err error
		if *tlsCert != "" && *tlsKey != "" {
			log.Printf("Starting HTTPS server on %s", *addr)
			err = server.ListenAndServeTLS(*tlsCert, *tlsKey)
		} else {
			log.Printf("Starting HTTP server on %s", *addr)
			err = server.ListenAndServe()
		}
		if err != nil && err != http.ErrServerClosed {
			log.Printf("Server error: %v", err)
		}
	}()

	// Wait for shutdown signal
	sigChan := make(chan os.Signal, 1)
	signal.Notify(sigChan, syscall.SIGINT, syscall.SIGTERM)
	<-sigChan

	log.Println("Shutting down...")
	close(s.shutdownChan)

	// Graceful shutdown
	ctx, cancel := context.WithTimeout(context.Background(), 10*time.Second)
	defer cancel()
	server.Shutdown(ctx)

	s.wg.Wait()
	log.Println("Server stopped")
	return nil
}

func (s *Server) handleWebSocket(w http.ResponseWriter, r *http.Request) {
	conn, err := upgrader.Upgrade(w, r, nil)
	if err != nil {
		log.Printf("WebSocket upgrade failed: %v", err)
		return
	}

	clientSession := session.NewSession(conn, s.gateway)
	s.addSession(clientSession)

	s.wg.Add(1)
	go func() {
		defer s.wg.Done()
		clientSession.Run()
		s.removeSession(clientSession.ID())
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
	ticker := time.NewTicker(1 * time.Second)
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

	log.Printf("FFNOVA 1.62.2 Server starting...")
	log.Printf("Protocol version: %d", ProtocolVersion)
	log.Printf("Server ID: %s", ServerID)

	server := NewServer()
	if err := server.Run(); err != nil {
		log.Fatalf("Server failed: %v", err)
	}
}