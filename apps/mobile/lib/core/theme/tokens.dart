import 'package:flutter/material.dart';

/// Design tokens from /DESIGN.md ("Say Briefly" style reference). Single source of truth for the app.
abstract final class Tokens {
  // Colours
  static const forestInk = Color(0xFF1A3300);
  static const highlighterYellow = Color(0xFFFFE95C);
  static const creamPaper = Color(0xFFFCFAF5);
  static const pencilGray = Color(0xFFB6B6B6);
  static const whisperGray = Color(0xFFF1F1F1);
  static const stickyTeal = Color(0xFFA8E5E5);
  static const stickyMint = Color(0xFFD5F5C2);
  static const stickyBlush = Color(0xFFF6D0FF);
  static const terracotta = Color(0xFFCB5521);

  // Shape
  static const double radiusButton = 6;
  static const double radiusCard = 12;
  static const double radiusNav = 16;
  static const double radiusTag = 9999;

  // Spacing (8px base)
  static const double unit = 8;
  static const double s1 = 8, s2 = 16, s3 = 24, s4 = 32, s5 = 40, s6 = 48;
  static const double pagePadding = 16;
  static const double minTouchTarget = 48;

  // Fonts
  static const fontDisplay = 'Bricolage Grotesque';
  static const fontBody = 'Inter';
  static const fontMono = 'Roboto Mono';
}
