import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/app_theme.dart';
import '../../../core/theme/tokens.dart';
import '../../../shared/widgets/state_views.dart';
import '../data/agent_models.dart';
import 'agent_controller.dart';

class AgentScreen extends ConsumerStatefulWidget {
  const AgentScreen({super.key});
  @override
  ConsumerState<AgentScreen> createState() => _AgentScreenState();
}

class _AgentScreenState extends ConsumerState<AgentScreen> {
  final _input = TextEditingController();
  final _scroll = ScrollController();

  @override
  void dispose() {
    _input.dispose();
    _scroll.dispose();
    super.dispose();
  }

  Future<void> _send() async {
    final text = _input.text.trim();
    if (text.isEmpty || ref.read(agentControllerProvider).sending) return;
    _input.clear();
    await ref.read(agentControllerProvider.notifier).send(text);
    final restore = ref.read(agentControllerProvider).restoreText;
    if (restore != null && _input.text.isEmpty) _input.text = restore;
    if (_scroll.hasClients) _scroll.jumpTo(_scroll.position.maxScrollExtent);
  }

  Future<void> _history() async {
    ref.invalidate(threadsProvider);
    final id = await showModalBottomSheet<String>(
      context: context,
      backgroundColor: Tokens.creamPaper,
      builder: (ctx) => Consumer(
        builder: (ctx, ref, _) {
          final threads = ref.watch(threadsProvider);
          return threads.when(
            loading: () => const LoadingView(label: 'Loading conversations'),
            error: (e, _) => ErrorView(
              error: e,
              onRetry: () => ref.invalidate(threadsProvider),
            ),
            data: (items) => items.isEmpty
                ? const EmptyView(title: 'No conversations yet')
                : ListView(
                    children: [
                      for (final t in items)
                        ListTile(
                          title: Text(t.title),
                          onTap: () => Navigator.pop(ctx, t.id),
                        ),
                    ],
                  ),
          );
        },
      ),
    );
    if (id != null) await ref.read(agentControllerProvider.notifier).open(id);
  }

  @override
  Widget build(BuildContext context) {
    final s = ref.watch(agentControllerProvider);
    return Scaffold(
      appBar: AppBar(
        title: const Text('Career agent'),
        actions: [
          IconButton(
            tooltip: 'Conversations',
            icon: const Icon(Icons.history),
            onPressed: _history,
          ),
          IconButton(
            tooltip: 'New conversation',
            icon: const Icon(Icons.add_comment_outlined),
            onPressed: ref
                .read(agentControllerProvider.notifier)
                .newConversation,
          ),
        ],
      ),
      body: Column(
        children: [
          Expanded(
            child: s.messages.isEmpty && !s.sending
                ? Padding(
                    padding: const EdgeInsets.all(Tokens.s4),
                    child: Center(
                      child: Column(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Text(
                            'Ask me to find jobs, explain a match, or remember what you want.',
                            textAlign: TextAlign.center,
                            style: Theme.of(context).textTheme.titleMedium,
                          ),
                          const SizedBox(height: 8),
                          const Text(
                            'Try: "Find remote data analyst roles" or "I only want hybrid jobs in Pune".',
                            textAlign: TextAlign.center,
                          ),
                        ],
                      ),
                    ),
                  )
                : ListView(
                    controller: _scroll,
                    padding: const EdgeInsets.all(Tokens.pagePadding),
                    children: [
                      for (final m in s.messages) _Bubble(m),
                      if (s.sending)
                        const Padding(
                          padding: EdgeInsets.all(8),
                          child: Text('Working on it…'),
                        ),
                      if (s.error != null)
                        Container(
                          margin: const EdgeInsets.only(top: 8),
                          padding: const EdgeInsets.all(12),
                          decoration: BoxDecoration(
                            border: Border.all(color: Tokens.terracotta),
                            borderRadius: BorderRadius.circular(
                              Tokens.radiusCard,
                            ),
                          ),
                          child: Text(
                            errorMessage(s.error!),
                            style: const TextStyle(color: Tokens.terracotta),
                          ),
                        ),
                    ],
                  ),
          ),
          SafeArea(
            top: false,
            child: Padding(
              padding: const EdgeInsets.all(Tokens.s1),
              child: ValueListenableBuilder<TextEditingValue>(
                valueListenable: _input,
                builder: (context, value, _) => Row(
                  crossAxisAlignment: CrossAxisAlignment.end,
                  children: [
                    Expanded(
                      child: TextField(
                        controller: _input,
                        minLines: 1,
                        maxLines: 4,
                        maxLength: 4000,
                        textInputAction: TextInputAction.newline,
                        decoration: const InputDecoration(
                          hintText: 'Message the career agent…',
                          counterText: '',
                        ),
                      ),
                    ),
                    const SizedBox(width: 8),
                    FilledButton(
                      onPressed: s.sending || value.text.trim().isEmpty
                          ? null
                          : _send,
                      child: const Text('Send'),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _Bubble extends StatelessWidget {
  const _Bubble(this.m);
  final ChatMessage m;

  @override
  Widget build(BuildContext context) {
    final user = m.isUser;
    return Align(
      alignment: user ? Alignment.centerRight : Alignment.centerLeft,
      child: Container(
        margin: const EdgeInsets.only(bottom: 12),
        constraints: BoxConstraints(
          maxWidth: MediaQuery.of(context).size.width * 0.85,
        ),
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: user ? Tokens.forestInk : Tokens.stickyMint,
          borderRadius: BorderRadius.circular(Tokens.radiusCard),
        ),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              m.content,
              style: TextStyle(
                color: user ? Tokens.creamPaper : Tokens.forestInk,
                fontFamily: Tokens.fontBody,
              ),
            ),
            if (!user && m.toolCalls.isNotEmpty) ...[
              const SizedBox(height: 8),
              Wrap(
                spacing: 6,
                runSpacing: 6,
                children: [for (final t in m.toolCalls) _ToolChip(t)],
              ),
            ],
          ],
        ),
      ),
    );
  }
}

class _ToolChip extends StatelessWidget {
  const _ToolChip(this.t);
  final ToolCallInfo t;
  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 2),
    decoration: BoxDecoration(
      color: t.ok ? Tokens.creamPaper : Tokens.terracotta,
      borderRadius: BorderRadius.circular(Tokens.radiusTag),
    ),
    child: Text(
      t.ok ? '${t.tool} ✓' : '${t.tool} — failed (${t.errorCode ?? 'error'})',
      style: AppTheme.mono(color: t.ok ? Tokens.forestInk : Tokens.creamPaper),
    ),
  );
}
