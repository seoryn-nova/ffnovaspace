package protocol

type MessageId uint32

const (
	MessageId_ClientHello          MessageId = 1
	MessageId_ServerHello          MessageId = 2
	MessageId_TestSessionRequest   MessageId = 3
	MessageId_TestSessionResponse  MessageId = 4
	MessageId_JoinLobbyRequest     MessageId = 5
	MessageId_JoinLobbyResponse    MessageId = 6
	MessageId_LeaveLobbyRequest    MessageId = 7
	MessageId_LobbyStateUpdate     MessageId = 8
	MessageId_MatchmakingRequest   MessageId = 9
	MessageId_MatchmakingResponse  MessageId = 10
	MessageId_MatchPrepare         MessageId = 11
	MessageId_Heartbeat            MessageId = 12
	MessageId_HeartbeatAck         MessageId = 13
	MessageId_ErrorResponse        MessageId = 14
	MessageId_DisconnectNotice     MessageId = 15

	// Gameplay messages
	MessageId_PlayerAction          MessageId = 16
	MessageId_CombatEvent           MessageId = 17
	MessageId_PositionUpdate        MessageId = 18
	MessageId_MatchStateUpdate      MessageId = 19
	MessageId_RoundResult           MessageId = 20
	MessageId_MatchResult           MessageId = 21
	MessageId_RespawnRequest        MessageId = 22
	MessageId_ZoneUpdate            MessageId = 23
	MessageId_AirdropInfo           MessageId = 24
	MessageId_ObjectiveUpdate       MessageId = 31
	MessageId_WeaponUpgrade         MessageId = 25
	MessageId_VehicleStateUpdate    MessageId = 26
	MessageId_EnterVehicleRequest   MessageId = 27
	MessageId_ExitVehicleRequest    MessageId = 28
	MessageId_BotCommand            MessageId = 29
	MessageId_BotStateUpdate        MessageId = 30

	MessageId_Envelope             MessageId = 255
)

type ErrorCode int32

const (
	ErrorCode_Unknown                 ErrorCode = 0
	ErrorCode_InvalidProtocolVersion  ErrorCode = 1001
	ErrorCode_AuthenticationFailed    ErrorCode = 1002
	ErrorCode_SessionExpired          ErrorCode = 1003
	ErrorCode_LobbyNotFound           ErrorCode = 2001
	ErrorCode_LobbyFull               ErrorCode = 2002
	ErrorCode_LobbyClosed             ErrorCode = 2003
	ErrorCode_MatchmakingFailed       ErrorCode = 3001
	ErrorCode_MatchNotFound           ErrorCode = 3002
	ErrorCode_InvalidGameMode         ErrorCode = 3003
	ErrorCode_ValidationFailed        ErrorCode = 4001
	ErrorCode_CheatDetected           ErrorCode = 4002
	ErrorCode_RateLimited             ErrorCode = 4003
	ErrorCode_InternalServerError     ErrorCode = 5000
)

const ProtocolVersion = 1