import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:nextmove_mobile/core/providers.dart';
import 'package:nextmove_mobile/core/theme/app_theme.dart';
import 'package:nextmove_mobile/features/auth/presentation/auth_screen.dart';
import 'package:nextmove_mobile/routing/router.dart';

import '../support/harness.dart';

void main() {
  group('auth controller', () {
    test(
      'restores a persisted demo identity, normalises email and signs out',
      () async {
        final c = await makeContainer(identity: 'old@example.com');
        addTearDown(c.dispose);
        expect(c.read(authProvider).identity, 'old@example.com');
        await c.read(authProvider.notifier).signInDemo('  Dev@Example.com ');
        expect(c.read(authProvider).identity, 'dev@example.com');
        await c.read(authProvider.notifier).signOut();
        expect(c.read(authProvider).signedIn, isFalse);
      },
    );

    test('rejects a malformed demo email', () async {
      final c = await makeContainer(identity: null);
      addTearDown(c.dispose);
      expect(
        () => c.read(authProvider.notifier).signInDemo('nope'),
        throwsA(isA<FormatException>()),
      );
    });
  });

  group('placeholder login/signup', () {
    testWidgets(
      'login shows the pending notice, never calls the network and stores no password',
      (t) async {
        final c = await pumpApp(
          t,
          const AuthScreen(mode: AuthMode.login),
          identity: null,
          demoAuth: false,
        );
        expect(find.textContaining('not connected yet'), findsOneWidget);
        await t.enterText(
          find.widgetWithText(TextFormField, 'Email'),
          'me@example.com',
        );
        await t.enterText(
          find.widgetWithText(TextFormField, 'Password'),
          'hunter2-secret',
        );
        await t.ensureVisible(find.text('Log in').last);
        await t.tap(find.text('Log in').last);
        await t.pump();
        expect(find.textContaining('pending'), findsOneWidget);
        expect(c.read(authProvider).signedIn, isFalse);
        final prefs = c.read(sharedPreferencesProvider);
        expect(
          prefs.getKeys().map((k) => prefs.get(k).toString()).join(),
          isNot(contains('hunter2')),
        );
        expect(
          find.textContaining('Demo access'),
          findsNothing,
        ); // disabled outside development
      },
    );

    testWidgets('signup has name/email/password and validates', (t) async {
      await pumpApp(
        t,
        const AuthScreen(mode: AuthMode.signup),
        identity: null,
        demoAuth: false,
      );
      expect(find.widgetWithText(TextFormField, 'Name'), findsOneWidget);
      await t.ensureVisible(find.text('Create account').last);
      await t.tap(find.text('Create account').last);
      await t.pump();
      expect(find.textContaining('required'), findsWidgets);
      expect(find.textContaining('pending'), findsNothing);
    });

    testWidgets('demo access is clearly labelled, validates and signs in', (
      t,
    ) async {
      final c = await pumpApp(
        t,
        const AuthScreen(mode: AuthMode.login),
        identity: null,
        demoAuth: true,
      );
      expect(find.textContaining('Development only'), findsOneWidget);
      expect(find.textContaining('not real authentication'), findsOneWidget);
      await t.enterText(
        find.widgetWithText(TextFormField, 'Demo email'),
        'bad',
      );
      await t.ensureVisible(find.text('Continue with demo access'));
      await t.tap(find.text('Continue with demo access'));
      await t.pump();
      expect(find.textContaining('valid email'), findsWidgets);
      expect(c.read(authProvider).signedIn, isFalse);
      await t.enterText(
        find.widgetWithText(TextFormField, 'Demo email'),
        'demo@nextmove.dev',
      );
      await t.ensureVisible(find.text('Continue with demo access'));
      await t.tap(find.text('Continue with demo access'));
      await t.pump();
      expect(c.read(authProvider).identity, 'demo@nextmove.dev');
    });
  });

  group('router guard', () {
    Future<ProviderContainer> boot(WidgetTester t, {String? identity}) async {
      final c = await makeContainer(identity: identity);
      addTearDown(c.dispose);
      await t.pumpWidget(
        UncontrolledProviderScope(
          container: c,
          child: Consumer(
            builder: (_, ref, _) => MaterialApp.router(
              theme: AppTheme.light(),
              routerConfig: ref.watch(routerProvider),
            ),
          ),
        ),
      );
      await t.pumpAndSettle();
      return c;
    }

    testWidgets('signed-out users are sent to login', (t) async {
      await boot(t);
      expect(find.byType(AuthScreen), findsOneWidget);
    });

    testWidgets(
      'sign-in moves the user into the app shell and sign-out returns to login',
      (t) async {
        final c = await boot(t);
        await c.read(authProvider.notifier).signInDemo('a@b.co');
        await t.pumpAndSettle();
        expect(find.byType(NavigationBar), findsOneWidget);
        await c.read(authProvider.notifier).signOut();
        await t.pumpAndSettle();
        expect(find.byType(AuthScreen), findsOneWidget);
      },
    );
  });
}
