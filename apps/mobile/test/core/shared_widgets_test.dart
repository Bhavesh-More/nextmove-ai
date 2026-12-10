import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:nextmove_mobile/core/network/api_client.dart';
import 'package:nextmove_mobile/core/theme/app_theme.dart';
import 'package:nextmove_mobile/core/theme/tokens.dart';
import 'package:nextmove_mobile/shared/widgets/state_views.dart';
import 'package:nextmove_mobile/shared/widgets/widgets.dart';

Widget wrap(Widget w) => MaterialApp(
  theme: AppTheme.light(),
  home: Scaffold(body: SingleChildScrollView(child: w)),
);

void main() {
  testWidgets(
    'PrimaryButton shows the arrow glyph, fires onPressed, and is inert while loading',
    (t) async {
      var taps = 0;
      await t.pumpWidget(
        wrap(
          PrimaryButton(
            label: 'Find jobs',
            arrow: true,
            onPressed: () => taps++,
          ),
        ),
      );
      expect(find.text('→'), findsOneWidget);
      await t.tap(find.text('Find jobs'));
      expect(taps, 1);

      await t.pumpWidget(
        wrap(
          PrimaryButton(label: 'Save', loading: true, onPressed: () => taps++),
        ),
      );
      await t.tap(find.byType(FilledButton), warnIfMissed: false);
      expect(taps, 1);
      expect(find.byType(CircularProgressIndicator), findsOneWidget);
    },
  );

  testWidgets('ScoreBar clamps and exposes semantics', (t) async {
    await t.pumpWidget(
      wrap(
        const Column(
          children: [
            ScoreBar(label: 'Skills', value: 140),
            ScoreBar(label: 'Experience', value: -4),
          ],
        ),
      ),
    );
    expect(find.bySemanticsLabel('Skills: 100 out of 100'), findsOneWidget);
    expect(find.bySemanticsLabel('Experience: 0 out of 100'), findsOneWidget);
  });

  testWidgets('StickyCard uses pastel fills and 12px radius with no shadow', (
    t,
  ) async {
    await t.pumpWidget(
      wrap(const StickyCard(tone: CardTone.mint, child: Text('hi'))),
    );
    final box = t.widget<Container>(
      find
          .descendant(
            of: find.byType(StickyCard),
            matching: find.byType(Container),
          )
          .first,
    );
    final deco = box.decoration! as BoxDecoration;
    expect(deco.color, Tokens.stickyMint);
    expect(deco.borderRadius, BorderRadius.circular(12));
    expect(deco.boxShadow, isNull);
  });

  testWidgets('TagPill renders text', (t) async {
    await t.pumpWidget(wrap(const TagPill('remote', tone: CardTone.teal)));
    expect(find.text('remote'), findsOneWidget);
  });

  testWidgets('ErrorView shows API messages, hides internals, and retries', (
    t,
  ) async {
    var retries = 0;
    await t.pumpWidget(
      wrap(
        ErrorView(
          error: ApiException(
            503,
            'llm_not_configured',
            'The AI provider is not configured on this server',
          ),
          onRetry: () => retries++,
        ),
      ),
    );
    expect(find.textContaining('not configured'), findsOneWidget);
    await t.tap(find.text('Try again'));
    expect(retries, 1);
    await t.pumpWidget(wrap(ErrorView(error: StateError('kaboom internal'))));
    expect(find.textContaining('Something went wrong'), findsOneWidget);
    expect(find.textContaining('kaboom'), findsNothing);
  });

  testWidgets('EmptyView and LoadingView', (t) async {
    await t.pumpWidget(
      wrap(
        const EmptyView(
          title: 'No saved jobs',
          hint: 'Save a job to see it here.',
        ),
      ),
    );
    expect(find.text('No saved jobs'), findsOneWidget);
    await t.pumpWidget(wrap(const LoadingView(label: 'Loading jobs')));
    expect(find.text('Loading jobs…'), findsOneWidget);
  });
}
