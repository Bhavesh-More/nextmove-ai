import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/theme/app_theme.dart';
import '../../../core/theme/tokens.dart';
import '../../../shared/widgets/state_views.dart';
import '../../../shared/widgets/widgets.dart';
import '../../agent/presentation/agent_controller.dart';
import '../../jobs/data/job_models.dart';
import '../../jobs/data/jobs_repository.dart';
import '../../profile/presentation/profile_screen.dart';
import '../../saved/data/saved_models.dart';
import '../../saved/data/saved_repository.dart';

final recommendationsProvider = FutureProvider.autoDispose<RecommendationPage>(
  (ref) => ref.read(jobsRepositoryProvider).recommendations(pageSize: 5),
);
final savedForDashboardProvider = FutureProvider.autoDispose<List<SavedItem>>(
  (ref) => ref.read(savedRepositoryProvider).list(),
);

class DashboardScreen extends ConsumerWidget {
  const DashboardScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final profile = ref.watch(profileProvider);
    final recs = ref.watch(recommendationsProvider);
    final saved = ref.watch(savedForDashboardProvider);
    final threads = ref.watch(threadsProvider);
    final theme = Theme.of(context).textTheme;

    final gaps = <String, int>{};
    for (final r in recs.value?.items ?? const <RecommendationItem>[]) {
      for (final s in r.match.missingSkills) {
        gaps[s] = (gaps[s] ?? 0) + 1;
      }
    }
    final ranked = gaps.entries.toList()
      ..sort(
        (a, b) => b.value != a.value
            ? b.value.compareTo(a.value)
            : a.key.compareTo(b.key),
      );

    return Scaffold(
      appBar: AppBar(title: const Text('Dashboard')),
      body: RefreshIndicator(
        onRefresh: () async {
          ref.invalidate(profileProvider);
          ref.invalidate(recommendationsProvider);
          ref.invalidate(savedForDashboardProvider);
          ref.invalidate(threadsProvider);
        },
        child: ListView(
          padding: const EdgeInsets.all(Tokens.pagePadding),
          children: [
            profile.when(
              loading: () => const LoadingView(label: 'Loading profile'),
              error: (e, _) => ErrorView(
                error: e,
                onRetry: () => ref.invalidate(profileProvider),
              ),
              data: (p) => (p.headline ?? '').isEmpty && p.skills.isEmpty
                  ? StickyCard(
                      tone: CardTone.yellow,
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(
                            'Complete your profile',
                            style: theme.titleLarge,
                          ),
                          const SizedBox(height: 4),
                          const Text(
                            'Upload a resume or add your skills so recommendations reflect you.',
                          ),
                          const SizedBox(height: 12),
                          Wrap(
                            spacing: 8,
                            children: [
                              PrimaryButton(
                                label: 'Upload resume',
                                onPressed: () => context.push('/resume'),
                              ),
                              OutlineActionButton(
                                label: 'Edit profile',
                                onPressed: () => context.go('/profile'),
                              ),
                            ],
                          ),
                        ],
                      ),
                    )
                  : StickyCard(
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Text(p.headline ?? '', style: theme.headlineSmall),
                          Text(
                            [p.location, p.experienceLevel]
                                .whereType<String>()
                                .where((s) => s.isNotEmpty)
                                .join(' · '),
                          ),
                          const SizedBox(height: 8),
                          Wrap(
                            spacing: 8,
                            runSpacing: 8,
                            children: [
                              for (final i in p.careerInterests)
                                TagPill(i, tone: CardTone.mint),
                              for (final s in p.skills.take(8))
                                TagPill(s.name, mono: true),
                            ],
                          ),
                        ],
                      ),
                    ),
            ),
            const SizedBox(height: Tokens.s2),
            StickyCard(
              tone: CardTone.mint,
              child: Row(
                children: [
                  saved.when(
                    loading: () => const SizedBox(
                      width: 24,
                      height: 24,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    ),
                    error: (e, _) => const Text('–'),
                    data: (s) =>
                        Text('${s.length}', style: AppTheme.displayStyle(40)),
                  ),
                  const SizedBox(width: 16),
                  Expanded(child: Text('Saved jobs', style: theme.titleMedium)),
                  TextButton(
                    onPressed: () => context.go('/saved'),
                    child: const Text('View'),
                  ),
                ],
              ),
            ),
            const SectionTitle('Recommended jobs'),
            recs.when(
              loading: () =>
                  const LoadingView(label: 'Loading recommendations'),
              error: (e, _) => ErrorView(
                error: e,
                onRetry: () => ref.invalidate(recommendationsProvider),
              ),
              data: (r) => r.items.isEmpty
                  ? const EmptyView(
                      title: 'No recommendations yet',
                      hint:
                          'Add skills or a resume and we will match jobs to you.',
                    )
                  : Column(
                      children: [
                        for (final i in r.items)
                          Padding(
                            padding: const EdgeInsets.only(bottom: 8),
                            child: StickyCard(
                              onTap: () => context.push('/job/${i.job.id}'),
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(i.job.title, style: theme.titleMedium),
                                  Text(i.job.company, style: theme.bodySmall),
                                  const SizedBox(height: 8),
                                  ScoreBar(
                                    label: 'Match',
                                    value: i.match.overallScore,
                                  ),
                                ],
                              ),
                            ),
                          ),
                      ],
                    ),
            ),
            const SectionTitle('Skill gaps'),
            Text(
              'Most common required skills missing across your top matches.',
              style: theme.bodySmall,
            ),
            const SizedBox(height: 8),
            if (ranked.isEmpty) const Text('No gaps to show yet.'),
            for (final g in ranked.take(6))
              Container(
                margin: const EdgeInsets.only(bottom: 6),
                padding: const EdgeInsets.symmetric(
                  horizontal: 12,
                  vertical: 8,
                ),
                decoration: BoxDecoration(
                  color: Tokens.whisperGray,
                  borderRadius: BorderRadius.circular(Tokens.radiusButton),
                ),
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(g.key, style: AppTheme.mono(size: 14)),
                    Text('${g.value} ${g.value == 1 ? 'job' : 'jobs'}'),
                  ],
                ),
              ),
            const SectionTitle('Recent agent activity'),
            threads.when(
              loading: () => const LoadingView(label: 'Loading activity'),
              error: (e, _) => ErrorView(
                error: e,
                onRetry: () => ref.invalidate(threadsProvider),
              ),
              data: (t) => t.isEmpty
                  ? const Text(
                      'No agent activity yet. Start a conversation from the Agent tab.',
                    )
                  : Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        for (final x in t.take(4))
                          Padding(
                            padding: const EdgeInsets.only(bottom: 6),
                            child: Text(x.title),
                          ),
                      ],
                    ),
            ),
            const SizedBox(height: Tokens.s4),
          ],
        ),
      ),
    );
  }
}
