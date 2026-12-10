import 'package:flutter/material.dart';

import '../../../core/theme/app_theme.dart';
import '../../../core/theme/tokens.dart';
import '../../../shared/widgets/widgets.dart';
import '../data/job_models.dart';

const _kindLabel = {
  'confirmed': 'Confirmed',
  'unverified': 'Unverified',
  'missing': 'Missing',
  'inferred': 'Inferred',
  'excluded': 'Excluded',
};
const _kindTone = {
  'confirmed': CardTone.mint,
  'unverified': CardTone.yellow,
  'inferred': CardTone.teal,
};

class MatchBreakdown extends StatelessWidget {
  const MatchBreakdown({super.key, required this.match});
  final Match match;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context).textTheme;
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        if (match.excluded)
          StickyCard(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Excluded by your preferences',
                  style: theme.titleLarge?.copyWith(color: Tokens.terracotta),
                ),
                const SizedBox(height: 8),
                for (final r in match.exclusionReasons) Text('• $r'),
              ],
            ),
          )
        else
          StickyCard(
            tone: CardTone.mint,
            child: Column(
              children: [
                ScoreBar(
                  label: 'Overall match',
                  value: match.overallScore,
                  emphasis: true,
                ),
                const SizedBox(height: 8),
                ScoreBar(label: 'Skills', value: match.skillsScore),
                const SizedBox(height: 8),
                ScoreBar(label: 'Experience', value: match.experienceScore),
                const SizedBox(height: 8),
                ScoreBar(label: 'Preferences', value: match.preferenceScore),
                const SizedBox(height: 8),
                Text(
                  'Scores come from a fixed formula over your profile and this listing; no AI model invents them.',
                  style: theme.labelSmall,
                ),
              ],
            ),
          ),
        const SectionTitle('Why this match'),
        for (final line in match.explanation)
          Padding(
            padding: const EdgeInsets.only(bottom: 8),
            child: StickyCard(
              padding: const EdgeInsets.all(12),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Wrap(
                    crossAxisAlignment: WrapCrossAlignment.center,
                    spacing: 8,
                    children: [_KindBadge(line.kind), Text(line.text)],
                  ),
                  for (final e in line.evidence)
                    Text('↳ $e', style: AppTheme.mono()),
                ],
              ),
            ),
          ),
        if (match.uncertainties.isNotEmpty) ...[
          const SectionTitle("What we're unsure about"),
          for (final u in match.uncertainties)
            Padding(
              padding: const EdgeInsets.only(bottom: 8),
              child: StickyCard(
                tone: CardTone.plain,
                padding: const EdgeInsets.all(12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(u.text),
                    Text('↳ ${u.evidence}', style: AppTheme.mono()),
                  ],
                ),
              ),
            ),
        ],
      ],
    );
  }
}

class _KindBadge extends StatelessWidget {
  const _KindBadge(this.kind);
  final String kind;
  @override
  Widget build(BuildContext context) {
    final missing = kind == 'missing' || kind == 'excluded';
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 2),
      decoration: BoxDecoration(
        color: missing
            ? Tokens.terracotta
            : (_kindTone[kind] == CardTone.yellow
                  ? Tokens.highlighterYellow
                  : _kindTone[kind] == CardTone.teal
                  ? Tokens.stickyTeal
                  : Tokens.stickyMint),
        borderRadius: BorderRadius.circular(Tokens.radiusTag),
      ),
      child: Text(
        _kindLabel[kind] ?? kind,
        style: TextStyle(
          fontFamily: Tokens.fontBody,
          fontSize: 12,
          fontWeight: FontWeight.w500,
          color: missing ? Tokens.creamPaper : Tokens.forestInk,
        ),
      ),
    );
  }
}
