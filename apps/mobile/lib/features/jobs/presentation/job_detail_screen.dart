import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/app_theme.dart';
import '../../../core/theme/tokens.dart';
import '../../../shared/widgets/state_views.dart';
import '../../../shared/widgets/widgets.dart';
import '../../saved/presentation/saved_providers.dart';
import 'job_card.dart';
import 'jobs_controller.dart';
import 'match_breakdown.dart';

String _experience(int? min, int? max) {
  final lo = min ?? 0;
  if (lo == 0 && max == 0) return 'Entry level (no prior experience required)';
  if (max == null) return '$lo+ years';
  return lo == max ? '$lo years' : '$lo–$max years';
}

class JobDetailScreen extends ConsumerWidget {
  const JobDetailScreen({super.key, required this.jobId});
  final String jobId;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final detail = ref.watch(jobDetailProvider(jobId));
    final match = ref.watch(jobMatchProvider(jobId));
    final saved = ref.watch(savedIdsProvider);
    final theme = Theme.of(context).textTheme;

    return Scaffold(
      appBar: AppBar(title: const Text('Job')),
      body: detail.when(
        loading: () => const LoadingView(label: 'Loading job'),
        error: (e, _) => ErrorView(
          error: e,
          onRetry: () => ref.invalidate(jobDetailProvider(jobId)),
        ),
        data: (j) {
          final isSaved = saved.ids.contains(j.id);
          return ListView(
            padding: const EdgeInsets.all(Tokens.pagePadding),
            children: [
              Text(j.title, style: AppTheme.displayStyle(40)),
              const SizedBox(height: 8),
              Text(
                '${j.company} · ${j.locationRaw ?? 'Location not listed'}',
                style: theme.bodyLarge,
              ),
              const SizedBox(height: 12),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  if (j.isDemo)
                    const TagPill(
                      'demo listing',
                      tone: CardTone.yellow,
                      mono: true,
                    ),
                  TagPill(
                    employmentLabels[j.employmentType] ?? j.employmentType,
                    tone: CardTone.mint,
                  ),
                  if (j.workMode != 'unknown')
                    TagPill(j.workMode, tone: CardTone.teal),
                ],
              ),
              const SizedBox(height: 16),
              Align(
                alignment: Alignment.centerLeft,
                child: isSaved
                    ? OutlineActionButton(
                        label: 'Saved',
                        pressed: true,
                        loading: saved.busy == j.id,
                        onPressed: () =>
                            ref.read(savedIdsProvider.notifier).toggle(j.id),
                      )
                    : PrimaryButton(
                        label: 'Save job',
                        loading: saved.busy == j.id,
                        onPressed: () =>
                            ref.read(savedIdsProvider.notifier).toggle(j.id),
                      ),
              ),
              if (saved.error != null)
                Padding(
                  padding: const EdgeInsets.only(top: 8),
                  child: Text(
                    errorMessage(saved.error!),
                    style: const TextStyle(color: Tokens.terracotta),
                  ),
                ),
              const SectionTitle('Requirements'),
              Wrap(
                spacing: 8,
                runSpacing: 8,
                children: [
                  for (final s in j.requiredSkills) TagPill(s, mono: true),
                ],
              ),
              if (j.preferredSkills.isNotEmpty) ...[
                const SizedBox(height: 12),
                Text('Nice to have', style: theme.titleSmall),
                const SizedBox(height: 8),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: [
                    for (final s in j.preferredSkills) TagPill(s, mono: true),
                  ],
                ),
              ],
              if (j.experienceMinYears != null ||
                  j.experienceMaxYears != null) ...[
                const SizedBox(height: 12),
                Text(
                  'Experience: ${_experience(j.experienceMinYears, j.experienceMaxYears)}',
                ),
              ],
              const SectionTitle('Description'),
              // Third-party text: shown as plain text, never interpreted as markup.
              Text(j.description),
              const SizedBox(height: 16),
              match.when(
                loading: () => const LoadingView(label: 'Scoring your match'),
                error: (e, _) => ErrorView(
                  error: e,
                  onRetry: () => ref.invalidate(jobMatchProvider(jobId)),
                ),
                data: (m) => MatchBreakdown(match: m),
              ),
              const SizedBox(height: 32),
            ],
          );
        },
      ),
    );
  }
}
