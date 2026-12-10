import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../providers.dart';

const _identityKey = 'nextmove.demo_identity';
final _email = RegExp(r'^[^@\s]+@[^@\s]+\.[^@\s]+$');

class AuthState {
  const AuthState(this.identity);
  final String? identity;
  bool get signedIn => identity != null;
}

/// Auth boundary. Only a development demo identity exists today (an email sent as X-Demo-User).
/// A real provider should replace this controller; the router and API client only read `AuthState`.
class AuthController extends Notifier<AuthState> {
  @override
  AuthState build() =>
      AuthState(ref.read(sharedPreferencesProvider).getString(_identityKey));

  Future<void> signInDemo(String email) async {
    final clean = email.trim().toLowerCase();
    if (!_email.hasMatch(clean)) {
      throw const FormatException('Enter a valid email address');
    }
    await ref.read(sharedPreferencesProvider).setString(_identityKey, clean);
    state = AuthState(clean);
  }

  Future<void> signOut() async {
    await ref.read(sharedPreferencesProvider).remove(_identityKey);
    state = const AuthState(null);
  }
}
