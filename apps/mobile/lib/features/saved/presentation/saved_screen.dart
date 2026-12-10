import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';

import '../../../core/theme/tokens.dart';
import '../../../shared/widgets/state_views.dart';
import '../../../shared/widgets/widgets.dart';
import '../data/saved_models.dart';
import 'saved_providers.dart';

String _label(String s) => s[0].toUpperCase() + s.substring(1);

class SavedScreen extends ConsumerStatefulWidget {
  const SavedScreen({super.key});
  @override
  ConsumerState<SavedScreen> createState() => _SavedScreenState();
}

class _SavedScreenState extends ConsumerState<SavedScreen> {
  String? _error;

  Future<void> _run(Future<void> Function() action) async {
    setState(() => _error = null);
    try {
      await action();
    } catch (e) {
      if (mounted) setState(() => _error = errorMessage(e));
    }
  }

  @override
  Widget build(BuildContext context) {
    final list = ref.watch(savedListProvider);
    final ctrl = ref.read(savedListProvider.notifier);
    return Scaffold(
      appBar: AppBar(title: const Text('Saved jobs')),
      body: list.when(
        loading: () => const LoadingView(label: 'Loading saved jobs'),
        error: (e, _) => ErrorView(
          error: e,
          onRetry: () => ref.invalidate(savedListProvider),
        ),
        data: (items) => items.isEmpty
            ? const EmptyView(
                title: 'No saved jobs',
                hint: 'Save jobs you like and track them here.',
              )
            : ListView(
                padding: const EdgeInsets.all(Tokens.pagePadding),
                children: [
                  if (_error != null)
                    Padding(
                      padding: const EdgeInsets.only(bottom: 8),
                      child: Text(
                        _error!,
                        style: const TextStyle(color: Tokens.terracotta),
                      ),
                    ),
                  for (final i in items)
                    Padding(
                      padding: const EdgeInsets.only(bottom: 12),
                      child: StickyCard(
                        onTap: () => context.push('/job/${i.jobId}'),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.start,
                          children: [
                            Row(
                              children: [
                                Expanded(
                                  child: Text(
                                    i.job.title,
                                    style: Theme.of(
                                      context,
                                    ).textTheme.titleLarge,
                                  ),
                                ),
                                IconButton(
                                  tooltip: 'Remove from saved',
                                  icon: const Icon(Icons.delete_outline),
                                  onPressed: () =>
                                      _run(() => ctrl.remove(i.jobId)),
                                ),
                              ],
                            ),
                            Text(
                              '${i.job.company} · ${i.job.locationRaw ?? 'Location not listed'}',
                            ),
                            const SizedBox(height: 12),
                            if (i.match.excluded)
                              const Text(
                                'Excluded by your preferences',
                                style: TextStyle(
                                  color: Tokens.terracotta,
                                  fontWeight: FontWeight.w600,
                                ),
                              )
                            else
                              ScoreBar(
                                label: 'Match score',
                                value: i.match.overallScore,
                                emphasis: true,
                              ),
                            const SizedBox(height: 8),
                            DropdownButton<String>(
                              value: i.status,
                              isExpanded: true,
                              underline: const SizedBox.shrink(),
                              items: [
                                for (final s in savedStatuses)
                                  DropdownMenuItem(
                                    value: s,
                                    child: Text(_label(s)),
                                  ),
                              ],
                              onChanged: (v) {
                                if (v != null) {
                                  _run(() => ctrl.setStatus(i.jobId, v));
                                }
                              },
                            ),
                          ],
                        ),
                      ),
                    ),
                ],
              ),
      ),
    );
  }
}
