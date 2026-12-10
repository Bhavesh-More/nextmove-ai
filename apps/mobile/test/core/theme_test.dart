import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:nextmove_mobile/core/theme/app_theme.dart';
import 'package:nextmove_mobile/core/theme/tokens.dart';

void main() {
  test('colour tokens match DESIGN.md exactly', () {
    expect(Tokens.forestInk, const Color(0xFF1A3300));
    expect(Tokens.highlighterYellow, const Color(0xFFFFE95C));
    expect(Tokens.creamPaper, const Color(0xFFFCFAF5));
    expect(Tokens.pencilGray, const Color(0xFFB6B6B6));
    expect(Tokens.whisperGray, const Color(0xFFF1F1F1));
    expect(Tokens.stickyTeal, const Color(0xFFA8E5E5));
    expect(Tokens.stickyMint, const Color(0xFFD5F5C2));
    expect(Tokens.stickyBlush, const Color(0xFFF6D0FF));
    expect(Tokens.terracotta, const Color(0xFFCB5521));
  });

  test('shape and spacing tokens follow the design system', () {
    expect(Tokens.radiusButton, 6);
    expect(Tokens.radiusCard, 12);
    expect(Tokens.radiusNav, 16);
    expect(Tokens.unit, 8);
  });

  test('theme uses forest ink on cream, never pure black', () {
    final t = AppTheme.light();
    expect(t.useMaterial3, isTrue);
    expect(t.scaffoldBackgroundColor, Tokens.creamPaper);
    expect(t.colorScheme.primary, Tokens.forestInk);
    expect(t.colorScheme.onSurface, Tokens.forestInk);
    expect(t.colorScheme.error, Tokens.terracotta);
    expect(t.textTheme.bodyMedium!.color, isNot(const Color(0xFF000000)));
  });

  test('buttons are 6px radius, cards 12px and flat', () {
    final t = AppTheme.light();
    final shape =
        t.filledButtonTheme.style!.shape!.resolve({}) as RoundedRectangleBorder;
    expect(shape.borderRadius, BorderRadius.circular(6));
    expect(t.cardTheme.elevation, 0);
    final card = t.cardTheme.shape as RoundedRectangleBorder;
    expect(card.borderRadius, BorderRadius.circular(12));
  });

  test(
    'display type is Bricolage 800 with positive tracking; body is Inter',
    () {
      final t = AppTheme.light();
      expect(AppTheme.displayStyle(40).fontFamily, 'Bricolage Grotesque');
      expect(AppTheme.displayStyle(40).fontWeight, FontWeight.w800);
      expect(AppTheme.displayStyle(40).letterSpacing, greaterThan(0));
      expect(t.textTheme.bodyMedium!.fontFamily, 'Inter');
    },
  );
}
