import 'package:flutter/material.dart';

import '../../core/theme/app_theme.dart';
import '../../core/theme/tokens.dart';

enum CardTone { plain, mint, teal, blush, yellow }

Color _fill(CardTone t) => switch (t) {
  CardTone.plain => Tokens.creamPaper,
  CardTone.mint => Tokens.stickyMint,
  CardTone.teal => Tokens.stickyTeal,
  CardTone.blush => Tokens.stickyBlush,
  CardTone.yellow => Tokens.highlighterYellow,
};

/// Sticky-note card: colour fill separates it, no shadow (DESIGN.md). Plain cards use a 1px ink border.
class StickyCard extends StatelessWidget {
  const StickyCard({
    super.key,
    required this.child,
    this.tone = CardTone.plain,
    this.padding = const EdgeInsets.all(Tokens.s3),
    this.onTap,
  });
  final Widget child;
  final CardTone tone;
  final EdgeInsets padding;
  final VoidCallback? onTap;

  @override
  Widget build(BuildContext context) {
    final box = Container(
      width: double.infinity,
      padding: padding,
      decoration: BoxDecoration(
        color: _fill(tone),
        borderRadius: BorderRadius.circular(Tokens.radiusCard),
        border: tone == CardTone.plain
            ? Border.all(color: Tokens.forestInk.withValues(alpha: 0.8))
            : null,
      ),
      child: child,
    );
    if (onTap == null) return box;
    return Material(
      color: Colors.transparent,
      child: InkWell(
        borderRadius: BorderRadius.circular(Tokens.radiusCard),
        onTap: onTap,
        child: box,
      ),
    );
  }
}

class TagPill extends StatelessWidget {
  const TagPill(
    this.text, {
    super.key,
    this.tone = CardTone.plain,
    this.mono = false,
  });
  final String text;
  final CardTone tone;
  final bool mono;

  @override
  Widget build(BuildContext context) => Container(
    padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 3),
    decoration: BoxDecoration(
      color: tone == CardTone.plain ? null : _fill(tone),
      border: tone == CardTone.plain
          ? Border.all(color: Tokens.pencilGray)
          : null,
      borderRadius: BorderRadius.circular(Tokens.radiusTag),
    ),
    child: Text(
      text,
      style: mono ? AppTheme.mono() : Theme.of(context).textTheme.bodySmall,
    ),
  );
}

/// Filled forest-ink CTA with the design's arrow glyph. Inert while [loading].
class PrimaryButton extends StatelessWidget {
  const PrimaryButton({
    super.key,
    required this.label,
    required this.onPressed,
    this.arrow = false,
    this.loading = false,
    this.expanded = false,
  });
  final String label;
  final VoidCallback? onPressed;
  final bool arrow;
  final bool loading;
  final bool expanded;

  @override
  Widget build(BuildContext context) {
    final btn = FilledButton(
      onPressed: loading ? null : onPressed,
      child: loading
          ? const SizedBox(
              width: 20,
              height: 20,
              child: CircularProgressIndicator(
                strokeWidth: 2,
                color: Tokens.creamPaper,
              ),
            )
          : Row(
              mainAxisSize: MainAxisSize.min,
              children: [
                if (arrow) ...[const Text('→'), const SizedBox(width: 8)],
                Text(label),
              ],
            ),
    );
    return expanded ? SizedBox(width: double.infinity, child: btn) : btn;
  }
}

class OutlineActionButton extends StatelessWidget {
  const OutlineActionButton({
    super.key,
    required this.label,
    required this.onPressed,
    this.loading = false,
    this.pressed = false,
  });
  final String label;
  final VoidCallback? onPressed;
  final bool loading;
  final bool pressed;

  @override
  Widget build(BuildContext context) => Semantics(
    toggled: pressed ? true : null,
    child: OutlinedButton(
      onPressed: loading ? null : onPressed,
      child: loading
          ? const SizedBox(
              width: 16,
              height: 16,
              child: CircularProgressIndicator(strokeWidth: 2),
            )
          : Text(label),
    ),
  );
}

class ScoreBar extends StatelessWidget {
  const ScoreBar({
    super.key,
    required this.label,
    required this.value,
    this.emphasis = false,
  });
  final String label;
  final num value;
  final bool emphasis;

  @override
  Widget build(BuildContext context) {
    final v = value.round().clamp(0, 100);
    return Semantics(
      container: true,
      label: '$label: $v out of 100',
      child: ExcludeSemantics(
        child: Row(
          children: [
            SizedBox(
              width: 120,
              child: Text(
                label,
                style: Theme.of(context).textTheme.bodySmall?.copyWith(
                  fontWeight: emphasis ? FontWeight.w700 : FontWeight.w400,
                ),
              ),
            ),
            Expanded(
              child: ClipRRect(
                borderRadius: BorderRadius.circular(Tokens.radiusTag),
                child: Container(
                  height: 8,
                  decoration: BoxDecoration(
                    border: Border.all(
                      color: Tokens.forestInk.withValues(alpha: 0.4),
                    ),
                    borderRadius: BorderRadius.circular(Tokens.radiusTag),
                  ),
                  child: Align(
                    alignment: Alignment.centerLeft,
                    child: FractionallySizedBox(
                      widthFactor: v / 100,
                      child: Container(color: Tokens.forestInk),
                    ),
                  ),
                ),
              ),
            ),
            SizedBox(
              width: 32,
              child: Text(
                '$v',
                textAlign: TextAlign.right,
                style: AppTheme.mono(),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class SectionTitle extends StatelessWidget {
  const SectionTitle(this.text, {super.key});
  final String text;
  @override
  Widget build(BuildContext context) => Padding(
    padding: const EdgeInsets.only(top: Tokens.s3, bottom: Tokens.s1),
    child: Text(text, style: Theme.of(context).textTheme.titleLarge),
  );
}
