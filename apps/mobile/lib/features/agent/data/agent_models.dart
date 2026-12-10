import 'package:json_annotation/json_annotation.dart';

part 'agent_models.g.dart';

@JsonSerializable(fieldRename: FieldRename.snake, createToJson: false)
class ToolCallInfo {
  ToolCallInfo({required this.tool, required this.ok, this.error});
  factory ToolCallInfo.fromJson(Map<String, dynamic> json) =>
      _$ToolCallInfoFromJson(json);
  final String tool;
  final bool ok;
  final Map<String, dynamic>? error;

  String? get errorCode => error?['code'] as String?;
}

@JsonSerializable(fieldRename: FieldRename.snake, createToJson: false)
class AgentTurn {
  AgentTurn({
    required this.messageId,
    required this.reply,
    this.toolCalls = const [],
    this.steps = 0,
  });
  factory AgentTurn.fromJson(Map<String, dynamic> json) =>
      _$AgentTurnFromJson(json);
  final String messageId;
  final String reply;
  final List<ToolCallInfo> toolCalls;
  final int steps;
}

@JsonSerializable(fieldRename: FieldRename.snake, createToJson: false)
class ThreadSummary {
  ThreadSummary({required this.id, required this.title});
  factory ThreadSummary.fromJson(Map<String, dynamic> json) =>
      _$ThreadSummaryFromJson(json);
  final String id;
  final String title;
}

@JsonSerializable(fieldRename: FieldRename.snake, createToJson: false)
class ChatMessage {
  ChatMessage({
    required this.id,
    required this.role,
    required this.content,
    this.toolCalls = const [],
  });
  factory ChatMessage.fromJson(Map<String, dynamic> json) =>
      _$ChatMessageFromJson(json);
  final String id;
  final String role;
  final String content;
  final List<ToolCallInfo> toolCalls;
  bool get isUser => role == 'user';
}

@JsonSerializable(fieldRename: FieldRename.snake, createToJson: false)
class ThreadDetail {
  ThreadDetail({
    required this.id,
    required this.title,
    this.messages = const [],
  });
  factory ThreadDetail.fromJson(Map<String, dynamic> json) =>
      _$ThreadDetailFromJson(json);
  final String id;
  final String title;
  final List<ChatMessage> messages;
}
