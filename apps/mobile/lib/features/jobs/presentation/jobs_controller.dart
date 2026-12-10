import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../data/job_models.dart';
import '../data/jobs_repository.dart';

class JobsState {
  const JobsState({
    this.query = const JobQuery(),
    this.items = const [],
    this.total = 0,
    this.loading = true,
    this.loadingMore = false,
    this.error,
  });
  final JobQuery query;
  final List<JobListItem> items;
  final int total;
  final bool loading;
  final bool loadingMore;
  final Object? error;
  bool get hasMore => items.length < total;
}

class JobsController extends Notifier<JobsState> {
  @override
  JobsState build() {
    Future.microtask(() => _fetch(const JobQuery()));
    return const JobsState();
  }

  Future<void> _fetch(JobQuery q, {bool append = false}) async {
    state = JobsState(
      query: q,
      items: append ? state.items : const [],
      total: state.total,
      loading: !append,
      loadingMore: append,
    );
    try {
      final res = await ref.read(jobsRepositoryProvider).search(q);
      state = JobsState(
        query: q,
        items: append ? [...state.items, ...res.items] : res.items,
        total: res.total,
        loading: false,
      );
    } catch (e) {
      state = JobsState(
        query: q,
        items: append ? state.items : const [],
        total: state.total,
        loading: false,
        error: e,
      );
    }
  }

  /// Any change to the query restarts from page 1.
  Future<void> apply(JobQuery q) => _fetch(q.copyWith(page: 1));
  Future<void> retry() => _fetch(state.query);
  Future<void> loadMore() =>
      _fetch(state.query.copyWith(page: state.query.page + 1), append: true);
}

final jobsControllerProvider =
    NotifierProvider.autoDispose<JobsController, JobsState>(JobsController.new);

final jobDetailProvider = FutureProvider.autoDispose.family<JobDetail, String>(
  (ref, id) => ref.read(jobsRepositoryProvider).detail(id),
);
final jobMatchProvider = FutureProvider.autoDispose.family<Match, String>(
  (ref, id) => ref.read(jobsRepositoryProvider).match(id),
);
