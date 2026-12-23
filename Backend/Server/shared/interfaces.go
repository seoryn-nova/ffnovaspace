package shared

import "ffnova/backend/protocol"

type GatewayInterface interface {
	BroadcastToLobby(lobbyID string, msgID protocol.MessageId, pb interface{})
	SendToPlayer(accountID uint64, msgID protocol.MessageId, pb interface{})
	HandleMessage(sessionID string, msgID protocol.MessageId, payload []byte)
	HandleDisconnect(sessionID string)
}