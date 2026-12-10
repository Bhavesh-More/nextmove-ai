import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../data/agent_models.dart';
import '../data/agent_repository.dart';

class AgentState {
  const AgentState({
    this.threadId,
    this.messages = const [],
    this.sending = false,
    this.error,
    this.restoreText,
  });
  final String? threadId;
  final List<ChatMessage> messages;
  final bool sending;
  final Object? error;
  final String? restoreText;
}

class AgentController extends Notifier<AgentState> {
  @override
  AgentState build() => const AgentState();

  AgentRepository get _repo => ref.read(agentRepositoryProvider);

  void newConversation() => state = const AgentState();

  Future<void> open(String id) async {
    try {
      final t = await _repo.thread(id);
      state = AgentState(threadId: id, messages: t.messages);
    } catch (e) {
      state = AgentState(
        threadId: state.threadId,
        messages: state.messages,
        error: e,
      );
    }
  }

  Future<void> send(String content) async {
    final userMsg = ChatMessage(
      id: 'local-${state.messages.length}',
      role: 'user',
      content: content,
    );
    state = AgentState(
      threadId: state.threadId,
      messages: [...state.messages, userMsg],
      sending: true,
    );
    try {
      var id = state.threadId;
      id ??= (await _repo.createThread()).id;
      final turn = await _repo.send(id, content);
      state = AgentState(
        threadId: id,
        messages: [
          ...state.messages,
          ChatMessage(
            id: turn.messageId,
            role: 'assistant',
            content: turn.reply,
            toolCalls: turn.toolCalls,
          ),
        ],
      );
    } catch (e) {
      // keep the conversation; hand the text back so the user can retry without retyping
      state = AgentState(
        threadId: state.threadId,
        messages: state.messages,
        error: e,
        restoreText: content,
      );
    }
  }
}

final agentControllerProvider = NotifierProvider<AgentController, AgentState>(
  AgentController.new,
);
final threadsProvider = FutureProvider.autoDispose<List<ThreadSummary>>(
  (ref) => ref.read(agentRepositoryProvider).threads(),
);
