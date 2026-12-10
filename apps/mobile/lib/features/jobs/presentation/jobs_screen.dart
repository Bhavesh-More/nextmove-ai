import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/theme/tokens.dart';
import '../../../shared/widgets/state_views.dart';
import '../../saved/presentation/saved_providers.dart';
import '../data/jobs_repository.dart';
import 'job_card.dart';
import 'jobs_controller.dart';

class JobsScreen extends ConsumerStatefulWidget {
  const JobsScreen({super.key});
  @override
  ConsumerState<JobsScreen> createState() => _JobsScreenState();
}

class _JobsScreenState extends ConsumerState<JobsScreen> {
  final _search = TextEditingController();

  @override
  void dispose() {
    _search.dispose();
    super.dispose();
  }

  Future<void> _openFilters(JobQuery current) async {
    var employment = current.employmentType;
    var remote = current.remoteOnly;
    var sort = current.sort;
    final applied = await showModalBottomSheet<bool>(
      context: context,
      isScrollControlled: true,
      backgroundColor: Tokens.creamPaper,
      builder: (ctx) => StatefulBuilder(
        builder: (ctx, setSheet) => Padding(
          padding: EdgeInsets.fromLTRB(
            Tokens.s3,
            Tokens.s3,
            Tokens.s3,
            Tokens.s3 + MediaQuery.of(ctx).viewInsets.bottom,
          ),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text('Filters', style: Theme.of(ctx).textTheme.titleLarge),
              const SizedBox(height: 12),
              Text(
                'Employment type',
                style: Theme.of(ctx).textTheme.labelMedium,
              ),
              Wrap(
                spacing: 8,
                children: [
                  for (final e in [
                    (null, 'Any'),
                    ('full_time', 'Full-time'),
                    ('part_time', 'Part-time'),
                    ('contract', 'Contract'),
                    ('internship', 'Internship'),
                  ])
                    ChoiceChip(
                      label: Text(e.$2),
                      selected: employment == e.$1,
                      onSelected: (_) => setSheet(() => employment = e.$1),
                    ),
                ],
              ),
              SwitchListTile(
                contentPadding: EdgeInsets.zero,
                title: const Text('Remote only'),
                value: remote,
                onChanged: (v) => setSheet(() => remote = v),
              ),
              Text('Sort by', style: Theme.of(ctx).textTheme.labelMedium),
              Wrap(
                spacing: 8,
                children: [
                  for (final s in [
                    ('relevance', 'Relevance'),
                    ('newest', 'Newest'),
                  ])
                    ChoiceChip(
                      label: Text(s.$2),
                      selected: sort == s.$1,
                      onSelected: (_) => setSheet(() => sort = s.$1),
                    ),
                ],
              ),
              const SizedBox(height: 16),
              SizedBox(
                width: double.infinity,
                child: FilledButton(
                  onPressed: () => Navigator.pop(ctx, true),
                  child: const Text('Apply filters'),
                ),
              ),
            ],
          ),
        ),
      ),
    );
    if (applied == true) {
      await ref
          .read(jobsControllerProvider.notifier)
          .apply(
            current.copyWith(
              employmentType: employment,
              clearEmployment: employment == null,
              remoteOnly: remote,
              sort: sort,
            ),
          );
    }
  }

  @override
  Widget build(BuildContext context) {
    final s = ref.watch(jobsControllerProvider);
    final saved = ref.watch(savedIdsProvider);
    final ctrl = ref.read(jobsControllerProvider.notifier);

    return Scaffold(
      appBar: AppBar(title: const Text('Jobs')),
      body: ListView(
        padding: const EdgeInsets.all(Tokens.pagePadding),
        children: [
          Row(
            children: [
              Expanded(
                child: SearchBar(
                  controller: _search,
                  hintText: 'Search roles, skills, companies',
                  textInputAction: TextInputAction.search,
                  elevation: const WidgetStatePropertyAll(0),
                  backgroundColor: const WidgetStatePropertyAll(
                    Tokens.creamPaper,
                  ),
                  side: const WidgetStatePropertyAll(
                    BorderSide(color: Tokens.forestInk),
                  ),
                  shape: WidgetStatePropertyAll(
                    RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(Tokens.radiusButton),
                    ),
                  ),
                  onSubmitted: (v) => ctrl.apply(s.query.copyWith(q: v.trim())),
                ),
              ),
              const SizedBox(width: 8),
              Badge(
                isLabelVisible: s.query.activeFilters > 0,
                label: Text('${s.query.activeFilters}'),
                child: IconButton.outlined(
                  tooltip: 'Filters',
                  icon: const Icon(Icons.tune),
                  onPressed: () => _openFilters(s.query),
                ),
              ),
            ],
          ),
          if (saved.error != null)
            Padding(
              padding: const EdgeInsets.only(top: 8),
              child: Text(
                errorMessage(saved.error!),
                style: const TextStyle(color: Tokens.terracotta),
              ),
            ),
          const SizedBox(height: 16),
          if (s.loading) const LoadingView(label: 'Loading jobs'),
          if (s.error != null && !s.loading)
            ErrorView(error: s.error!, onRetry: ctrl.retry),
          if (!s.loading && s.error == null && s.items.isEmpty)
            const EmptyView(
              title: 'No jobs match these filters',
              hint:
                  'Try a broader search, remove a filter, or ask the agent to help.',
            ),
          if (!s.loading && s.items.isNotEmpty)
            Padding(
              padding: const EdgeInsets.only(bottom: 8),
              child: Text(
                '${s.total} jobs',
                style: Theme.of(context).textTheme.bodySmall,
              ),
            ),
          for (final job in s.items)
            Padding(
              padding: const EdgeInsets.only(bottom: 12),
              child: JobCard(
                job: job,
                saved: saved.ids.contains(job.id),
                busy: saved.busy == job.id,
                onToggleSave: () =>
                    ref.read(savedIdsProvider.notifier).toggle(job.id),
                onTap: () => context.push('/job/${job.id}'),
              ),
            ),
          if (s.items.isNotEmpty && s.hasMore)
            Center(
              child: s.loadingMore
                  ? const CircularProgressIndicator()
                  : OutlinedButton(
                      onPressed: ctrl.loadMore,
                      child: const Text('Load more'),
                    ),
            ),
        ],
      ),
    );
  }
}
