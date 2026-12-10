import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:nextmove_mobile/features/agent/data/agent_models.dart';
import 'package:nextmove_mobile/features/agent/data/agent_repository.dart';
import 'package:nextmove_mobile/features/agent/presentation/agent_screen.dart';
import 'package:nextmove_mobile/features/saved/data/saved_models.dart';
import 'package:nextmove_mobile/features/saved/data/saved_repository.dart';
import 'package:nextmove_mobile/features/saved/presentation/saved_screen.dart';

import '../support/fakes.dart';
import '../support/harness.dart';

AgentTurn turn(String reply, [List<ToolCallInfo> tools = const []]) =>
    AgentTurn(messageId: 'm', reply: reply, toolCalls: tools, steps: 1);

void main() {
  group('AgentScreen', () {
    testWidgets(
      'welcome state, then a message creates a thread and shows the reply with tool indicators',
      (t) async {
        final repo = FakeAgentRepository()
          ..responder = (_) => turn('Here are two Flutter roles.', [
            ToolCallInfo(tool: 'search_jobs', ok: true),
          ]);
        await pumpApp(
          t,
          const AgentScreen(),
          overrides: [agentRepositoryProvider.overrideWithValue(repo)],
        );
        await t.pumpAndSettle();
        expect(find.textContaining('Ask me to find jobs'), findsOneWidget);
        expect(
          tester(t, 'Send').onPressed,
          isNull,
        ); // blank message cannot be sent
        await t.enterText(find.byType(TextField), 'find flutter jobs');
        await t.pump();
        await t.tap(find.text('Send'));
        await t.pumpAndSettle();
        expect(repo.created, 1);
        expect(repo.sent, ['find flutter jobs']);
        expect(find.text('find flutter jobs'), findsOneWidget);
        expect(find.text('Here are two Flutter roles.'), findsOneWidget);
        expect(find.textContaining('search_jobs'), findsOneWidget);
        expect(find.textContaining('✓'), findsOneWidget);
      },
    );

    testWidgets('shows a working indicator while waiting', (t) async {
      final repo = FakeAgentRepository()..gate = Completer<void>();
      repo.responder = (_) => turn('done');
      await pumpApp(
        t,
        const AgentScreen(),
        overrides: [agentRepositoryProvider.overrideWithValue(repo)],
      );
      await t.pumpAndSettle();
      await t.enterText(find.byType(TextField), 'hi');
      await t.pump();
      await t.tap(find.text('Send'));
      await t.pump(); // request started, not finished
      expect(find.text('Working on it…'), findsOneWidget);
      expect(tester(t, 'Send').onPressed, isNull);
      repo.gate!.complete();
      await t.pumpAndSettle();
      expect(find.text('Working on it…'), findsNothing);
    });

    testWidgets('failed tool calls are shown as failed', (t) async {
      final repo = FakeAgentRepository()
        ..responder = (_) => turn('I could not save that job.', [
          ToolCallInfo(
            tool: 'save_job',
            ok: false,
            error: {'code': 'not_found'},
          ),
        ]);
      await pumpApp(
        t,
        const AgentScreen(),
        overrides: [agentRepositoryProvider.overrideWithValue(repo)],
      );
      await t.pumpAndSettle();
      await t.enterText(find.byType(TextField), 'save it');
      await t.pump();
      await t.tap(find.text('Send'));
      await t.pumpAndSettle();
      expect(find.textContaining('failed (not_found)'), findsOneWidget);
    });

    testWidgets(
      'provider errors are explained and the message is restored for retry',
      (t) async {
        final repo = FakeAgentRepository()
          ..sendError = apiError(
            'llm_not_configured',
            'The AI provider is not configured on this server',
            status: 503,
          );
        await pumpApp(
          t,
          const AgentScreen(),
          overrides: [agentRepositoryProvider.overrideWithValue(repo)],
        );
        await t.pumpAndSettle();
        await t.enterText(find.byType(TextField), 'hello');
        await t.pump();
        await t.tap(find.text('Send'));
        await t.pumpAndSettle();
        expect(find.textContaining('not configured'), findsOneWidget);
        expect(find.text('hello'), findsWidgets);
        expect(tester(t, 'Send').onPressed, isNotNull);
      },
    );

    testWidgets(
      'history sheet opens a past conversation; new conversation clears it',
      (t) async {
        final repo = FakeAgentRepository(
          threadList: [ThreadSummary(id: 't1', title: 'Flutter jobs')],
          details: {
            't1': ThreadDetail(
              id: 't1',
              title: 'Flutter jobs',
              messages: [
                ChatMessage(
                  id: 'a',
                  role: 'user',
                  content: 'find flutter jobs',
                ),
                ChatMessage(
                  id: 'b',
                  role: 'assistant',
                  content: 'Found 3.',
                  toolCalls: [ToolCallInfo(tool: 'search_jobs', ok: true)],
                ),
              ],
            ),
          },
        );
        await pumpApp(
          t,
          const AgentScreen(),
          overrides: [agentRepositoryProvider.overrideWithValue(repo)],
        );
        await t.pumpAndSettle();
        await t.tap(find.byTooltip('Conversations'));
        await t.pumpAndSettle();
        await t.tap(find.text('Flutter jobs'));
        await t.pumpAndSettle();
        expect(find.text('Found 3.'), findsOneWidget);
        await t.tap(find.byTooltip('New conversation'));
        await t.pumpAndSettle();
        expect(find.text('Found 3.'), findsNothing);
        expect(find.textContaining('Ask me to find jobs'), findsOneWidget);
      },
    );
  });

  group('SavedScreen', () {
    SavedItem item() => SavedItem(
      jobId: 'job-1',
      status: 'saved',
      savedAt: DateTime(2026),
      job: job(),
      match: match(),
    );

    testWidgets(
      'lists saved jobs with status and match; status change and removal call the API',
      (t) async {
        final saved = FakeSavedRepository([item()]);
        await pumpApp(
          t,
          const SavedScreen(),
          overrides: [savedRepositoryProvider.overrideWithValue(saved)],
        );
        await t.pumpAndSettle();
        expect(find.text('Backend Engineer'), findsOneWidget);
        expect(
          find.bySemanticsLabel(RegExp('Match score: 82 out of 100')),
          findsOneWidget,
        );
        await t.tap(find.byType(DropdownButton<String>));
        await t.pumpAndSettle();
        await t.tap(find.text('Applied').last);
        await t.pumpAndSettle();
        expect(saved.statuses['job-1'], 'applied');
        await t.tap(find.byTooltip('Remove from saved'));
        await t.pumpAndSettle();
        expect(saved.removed, ['job-1']);
        expect(find.textContaining('No saved jobs'), findsOneWidget);
      },
    );

    testWidgets('empty and error states', (t) async {
      final saved = FakeSavedRepository()
        ..listError = apiError('internal_error', 'Internal server error');
      await pumpApp(
        t,
        const SavedScreen(),
        overrides: [savedRepositoryProvider.overrideWithValue(saved)],
      );
      await t.pumpAndSettle();
      expect(find.textContaining('Internal server error'), findsOneWidget);
      await t.tap(find.text('Try again'));
      await t.pumpAndSettle();
      expect(find.textContaining('No saved jobs'), findsOneWidget);
    });
  });
}

FilledButton tester(WidgetTester t, String label) =>
    t.widget<FilledButton>(find.widgetWithText(FilledButton, label));
