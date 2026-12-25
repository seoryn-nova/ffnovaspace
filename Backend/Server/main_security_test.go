package main

import "testing"

func TestValidateListenerSecurity(t *testing.T) {
	tests := []struct {
		name    string
		address string
		cert    string
		key     string
		wantErr bool
	}{
		{name: "loopback TCP is allowed for local development", address: "127.0.0.1:7777"},
		{name: "localhost WebSocket is allowed for local development", address: "localhost:7778"},
		{name: "IPv6 loopback is allowed", address: "[::1]:7777"},
		{name: "wildcard plaintext TCP is rejected", address: ":7777", wantErr: true},
		{name: "IPv4 public plaintext TCP is rejected", address: "0.0.0.0:7777", wantErr: true},
		{name: "IPv6 wildcard plaintext TCP is rejected", address: "[::]:7777", wantErr: true},
		{name: "DNS public plaintext TCP is rejected", address: "beta.example.test:7777", wantErr: true},
		{name: "public TLS TCP is allowed", address: "0.0.0.0:7777", cert: "server.crt", key: "server.key"},
		{name: "incomplete TLS configuration is rejected", address: "127.0.0.1:7777", cert: "server.crt", wantErr: true},
	}
	for _, test := range tests {
		t.Run(test.name, func(t *testing.T) {
			err := validateListenerSecurity(test.address, test.cert, test.key)
			if (err != nil) != test.wantErr {
				t.Fatalf("validateListenerSecurity(%q) error = %v, wantErr %v", test.address, err, test.wantErr)
			}
		})
	}
}
