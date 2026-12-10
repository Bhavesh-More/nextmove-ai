// GENERATED CODE - DO NOT MODIFY BY HAND

part of 'agent_models.dart';

// **************************************************************************
// JsonSerializableGenerator
// **************************************************************************

ToolCallInfo _$ToolCallInfoFromJson(Map<String, dynamic> json) => ToolCallInfo(
  tool: json['tool'] as String,
  ok: json['ok'] as bool,
  error: json['error'] as Map<String, dynamic>?,
);

AgentTurn _$AgentTurnFromJson(Map<String, dynamic> json) => AgentTurn(
  messageId: json['message_id'] as String,
  reply: json['reply'] as String,
  toolCalls:
      (json['tool_calls'] as List<dynamic>?)
          ?.map((e) => ToolCallInfo.fromJson(e as Map<String, dynamic>))
          .toList() ??
      const [],
  steps: (json['steps'] as num?)?.toInt() ?? 0,
);

ThreadSummary _$ThreadSummaryFromJson(Map<String, dynamic> json) =>
    ThreadSummary(id: json['id'] as String, title: json['title'] as String);

ChatMessage _$ChatMessageFromJson(Map<String, dynamic> json) => ChatMessage(
  id: json['id'] as String,
  role: json['role'] as String,
  content: json['content'] as String,
  toolCalls:
      (json['tool_calls'] as List<dynamic>?)
          ?.map((e) => ToolCallInfo.fromJson(e as Map<String, dynamic>))
          .toList() ??
      const [],
);

ThreadDetail _$ThreadDetailFromJson(Map<String, dynamic> json) => ThreadDetail(
  id: json['id'] as String,
  title: json['title'] as String,
  messages:
      (json['messages'] as List<dynamic>?)
          ?.map((e) => ChatMessage.fromJson(e as Map<String, dynamic>))
          .toList() ??
      const [],
);
