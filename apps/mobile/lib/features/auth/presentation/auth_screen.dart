import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/providers.dart';
import '../../../core/theme/app_theme.dart';
import '../../../core/theme/tokens.dart';
import '../../../shared/widgets/widgets.dart';

enum AuthMode { login, signup }

/// PLACEHOLDER screen. Authentication is not integrated: nothing is sent to the backend and no
/// credential is stored. Replace `_submit` with the real provider call when one is chosen.
class AuthScreen extends ConsumerStatefulWidget {
  const AuthScreen({super.key, required this.mode});
  final AuthMode mode;
  @override
  ConsumerState<AuthScreen> createState() => _AuthScreenState();
}

class _AuthScreenState extends ConsumerState<AuthScreen> {
  final _form = GlobalKey<FormState>();
  final _name = TextEditingController();
  final _email = TextEditingController();
  final _password = TextEditingController();
  final _demoEmail = TextEditingController(text: 'demo@nextmove.dev');
  bool _submitted = false;
  String? _demoError;

  @override
  void dispose() {
    for (final c in [_name, _email, _password, _demoEmail]) {
      c.dispose();
    }
    super.dispose();
  }

  bool get _login => widget.mode == AuthMode.login;

  void _submit() {
    if (_form.currentState!.validate()) setState(() => _submitted = true);
  }

  Future<void> _demo() async {
    try {
      await ref.read(authProvider.notifier).signInDemo(_demoEmail.text);
    } on FormatException {
      setState(() => _demoError = 'Enter a valid email address.');
    }
  }

  @override
  Widget build(BuildContext context) {
    final demo = ref.watch(appConfigProvider).demoAuthEnabled;
    final theme = Theme.of(context).textTheme;
    return Scaffold(
      body: SafeArea(
        child: ListView(
          padding: const EdgeInsets.all(Tokens.pagePadding),
          children: [
            Row(
              children: [
                Container(
                  width: 40,
                  height: 40,
                  alignment: Alignment.center,
                  decoration: BoxDecoration(
                    color: Tokens.highlighterYellow,
                    borderRadius: BorderRadius.circular(6),
                  ),
                  child: Text('nm', style: AppTheme.displayStyle(18)),
                ),
                const SizedBox(width: 8),
                Text('NextMove AI', style: theme.titleLarge),
              ],
            ),
            const SizedBox(height: Tokens.s5),
            Text(
              _login ? 'Welcome back' : 'Start your next move',
              style: AppTheme.displayStyle(40),
            ),
            const SizedBox(height: 8),
            Text(
              _login
                  ? 'Log in to pick up your job search where you left off.'
                  : 'Create an account to save your profile, preferences and jobs.',
            ),
            const SizedBox(height: Tokens.s3),
            StickyCard(
              tone: CardTone.yellow,
              padding: const EdgeInsets.all(16),
              child: const Text(
                'Authentication is not connected yet. This screen shows the final layout only; nothing you type here is sent or saved.',
              ),
            ),
            const SizedBox(height: Tokens.s3),
            Form(
              key: _form,
              child: Column(
                children: [
                  if (!_login) ...[
                    TextFormField(
                      controller: _name,
                      decoration: const InputDecoration(labelText: 'Name'),
                      validator: (v) =>
                          (v ?? '').trim().isEmpty ? 'Name is required' : null,
                    ),
                    const SizedBox(height: 16),
                  ],
                  TextFormField(
                    controller: _email,
                    keyboardType: TextInputType.emailAddress,
                    decoration: const InputDecoration(labelText: 'Email'),
                    validator: (v) => (v ?? '').trim().isEmpty
                        ? 'Email is required'
                        : (RegExp(
                                r'^[^@\s]+@[^@\s]+\.[^@\s]+$',
                              ).hasMatch(v!.trim())
                              ? null
                              : 'Enter a valid email'),
                  ),
                  const SizedBox(height: 16),
                  TextFormField(
                    controller: _password,
                    obscureText: true,
                    decoration: const InputDecoration(labelText: 'Password'),
                    validator: (v) => (v ?? '').isEmpty
                        ? 'Password is required'
                        : (!_login && v!.length < 8
                              ? 'Use at least 8 characters'
                              : null),
                  ),
                  const SizedBox(height: 24),
                  PrimaryButton(
                    label: _login ? 'Log in' : 'Create account',
                    arrow: true,
                    expanded: true,
                    onPressed: _submit,
                  ),
                  if (_submitted)
                    const Padding(
                      padding: EdgeInsets.only(top: 12),
                      child: Text(
                        'Authentication integration is pending, so no account action was taken. Use development demo access if it is enabled.',
                      ),
                    ),
                ],
              ),
            ),
            const SizedBox(height: 16),
            Center(
              child: TextButton(
                onPressed: () => context.go(_login ? '/signup' : '/login'),
                child: Text(
                  _login
                      ? 'New here? Sign up'
                      : 'Already have an account? Log in',
                ),
              ),
            ),
            if (demo) ...[
              const SizedBox(height: Tokens.s2),
              StickyCard(
                tone: CardTone.teal,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text('Development only', style: AppTheme.mono()),
                    const SizedBox(height: 4),
                    const Text(
                      'Demo access is a local-development shortcut, not real authentication. It is disabled outside development.',
                    ),
                    const SizedBox(height: 12),
                    TextFormField(
                      controller: _demoEmail,
                      keyboardType: TextInputType.emailAddress,
                      decoration: InputDecoration(
                        labelText: 'Demo email',
                        errorText: _demoError,
                      ),
                      onChanged: (_) => setState(() => _demoError = null),
                    ),
                    const SizedBox(height: 12),
                    OutlinedButton(
                      onPressed: _demo,
                      child: const Text('Continue with demo access'),
                    ),
                  ],
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }
}
