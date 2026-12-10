import 'package:flutter/material.dart';

import 'tokens.dart';

abstract final class AppTheme {
  /// Display headlines only (>= 40px per DESIGN.md): Bricolage Grotesque 800 with positive tracking.
  static TextStyle displayStyle(double size, {Color? color}) => TextStyle(
    fontFamily: Tokens.fontDisplay,
    fontWeight: FontWeight.w800,
    fontVariations: const [FontVariation('wght', 800)],
    fontSize: size,
    height: 1.05,
    letterSpacing: size * 0.05,
    color: color ?? Tokens.forestInk,
  );

  static TextStyle mono({double size = 12, Color? color}) => TextStyle(
    fontFamily: Tokens.fontMono,
    fontSize: size,
    color: color ?? Tokens.forestInk,
  );

  static ThemeData light() {
    const ink = Tokens.forestInk;
    final scheme = ColorScheme.light(
      primary: ink,
      onPrimary: Tokens.creamPaper,
      secondary: Tokens.stickyMint,
      onSecondary: ink,
      tertiary: Tokens.highlighterYellow,
      onTertiary: ink,
      surface: Tokens.creamPaper,
      onSurface: ink,
      surfaceContainerHighest: Tokens.whisperGray,
      outline: ink,
      outlineVariant: Tokens.pencilGray,
      error: Tokens.terracotta,
      onError: Tokens.creamPaper,
    );
    TextStyle body(
      double size, {
      FontWeight w = FontWeight.w400,
      double h = 1.5,
    }) => TextStyle(
      fontFamily: Tokens.fontBody,
      fontSize: size,
      fontWeight: w,
      height: h,
      color: ink,
    );

    final text = TextTheme(
      headlineSmall: body(24, w: FontWeight.w700, h: 1.25),
      titleLarge: body(20, w: FontWeight.w700, h: 1.25),
      titleMedium: body(18, w: FontWeight.w600),
      titleSmall: body(16, w: FontWeight.w600),
      bodyLarge: body(18),
      bodyMedium: body(16),
      bodySmall: body(14),
      labelLarge: body(16, w: FontWeight.w500),
      labelMedium: body(14, w: FontWeight.w500),
      labelSmall: body(12, w: FontWeight.w500),
    );

    final buttonShape = RoundedRectangleBorder(
      borderRadius: BorderRadius.circular(Tokens.radiusButton),
    );
    const minSize = Size(Tokens.minTouchTarget, Tokens.minTouchTarget);

    return ThemeData(
      useMaterial3: true,
      colorScheme: scheme,
      scaffoldBackgroundColor: Tokens.creamPaper,
      textTheme: text,
      fontFamily: Tokens.fontBody,
      dividerColor: Tokens.pencilGray,
      appBarTheme: AppBarTheme(
        backgroundColor: Tokens.creamPaper,
        foregroundColor: ink,
        elevation: 0,
        scrolledUnderElevation: 0,
        surfaceTintColor: Colors.transparent,
        titleTextStyle: body(20, w: FontWeight.w700),
      ),
      filledButtonTheme: FilledButtonThemeData(
        style: FilledButton.styleFrom(
          backgroundColor: ink,
          foregroundColor: Tokens.creamPaper,
          shape: buttonShape,
          minimumSize: minSize,
          padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 14),
          textStyle: body(16, w: FontWeight.w500),
          elevation: 0,
        ),
      ),
      outlinedButtonTheme: OutlinedButtonThemeData(
        style: OutlinedButton.styleFrom(
          foregroundColor: ink,
          side: const BorderSide(color: ink),
          shape: buttonShape,
          minimumSize: minSize,
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 10),
          textStyle: body(14, w: FontWeight.w500),
        ),
      ),
      textButtonTheme: TextButtonThemeData(
        style: TextButton.styleFrom(
          foregroundColor: ink,
          shape: buttonShape,
          minimumSize: minSize,
        ),
      ),
      cardTheme: CardThemeData(
        elevation: 0,
        color: Tokens.creamPaper,
        margin: EdgeInsets.zero,
        surfaceTintColor: Colors.transparent,
        shape: RoundedRectangleBorder(
          borderRadius: BorderRadius.circular(Tokens.radiusCard),
          side: const BorderSide(color: ink),
        ),
      ),
      inputDecorationTheme: InputDecorationTheme(
        filled: true,
        fillColor: Tokens.creamPaper,
        contentPadding: const EdgeInsets.symmetric(
          horizontal: 12,
          vertical: 14,
        ),
        border: OutlineInputBorder(
          borderRadius: BorderRadius.circular(Tokens.radiusButton),
          borderSide: const BorderSide(color: ink),
        ),
        enabledBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(Tokens.radiusButton),
          borderSide: const BorderSide(color: ink),
        ),
        focusedBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(Tokens.radiusButton),
          borderSide: const BorderSide(color: ink, width: 2),
        ),
        errorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(Tokens.radiusButton),
          borderSide: const BorderSide(color: Tokens.terracotta),
        ),
        focusedErrorBorder: OutlineInputBorder(
          borderRadius: BorderRadius.circular(Tokens.radiusButton),
          borderSide: const BorderSide(color: Tokens.terracotta, width: 2),
        ),
        errorStyle: body(12).copyWith(color: Tokens.terracotta),
        hintStyle: body(16).copyWith(color: Tokens.pencilGray),
      ),
      navigationBarTheme: NavigationBarThemeData(
        backgroundColor: Tokens.creamPaper,
        indicatorColor: Tokens.stickyMint,
        surfaceTintColor: Colors.transparent,
        elevation: 0,
        labelTextStyle: WidgetStatePropertyAll(body(12, w: FontWeight.w500)),
        iconTheme: const WidgetStatePropertyAll(IconThemeData(color: ink)),
      ),
      chipTheme: ChipThemeData(
        backgroundColor: Tokens.creamPaper,
        side: const BorderSide(color: Tokens.pencilGray),
        shape: const StadiumBorder(),
        labelStyle: body(14),
      ),
      snackBarTheme: SnackBarThemeData(
        backgroundColor: ink,
        contentTextStyle: body(14).copyWith(color: Tokens.creamPaper),
        behavior: SnackBarBehavior.floating,
        shape: buttonShape,
      ),
    );
  }
}
