import 'dart:async';

import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../data/saved_models.dart';
import '../data/saved_repository.dart';

class SavedIdsState {
  const SavedIdsState({this.ids = const {}, this.busy, this.error});
  final Set<String> ids;
  final String? busy;
  final Object? error;
}

/// Which jobs are saved + toggling through the API. Failures leave the previous state untouched.
class SavedIdsController extends Notifier<SavedIdsState> {
  @override
  SavedIdsState build() {
    Future.microtask(_load);
    return const SavedIdsState();
  }

  Future<void> _load() async {
    try {
      final items = await ref.read(savedRepositoryProvider).list();
      state = SavedIdsState(ids: {for (final i in items) i.jobId});
    } catch (_) {
      // saved state is a convenience; screens still work without it
    }
  }

  Future<void> toggle(String jobId) async {
    final saved = state.ids.contains(jobId);
    state = SavedIdsState(ids: state.ids, busy: jobId);
    try {
      final repo = ref.read(savedRepositoryProvider);
      if (saved) {
        await repo.remove(jobId);
      } else {
        await repo.save(jobId);
      }
      final next = {...state.ids};
      saved ? next.remove(jobId) : next.add(jobId);
      state = SavedIdsState(ids: next);
    } catch (e) {
      state = SavedIdsState(ids: state.ids, error: e);
    }
  }
}

final savedIdsProvider = NotifierProvider<SavedIdsController, SavedIdsState>(
  SavedIdsController.new,
);

class SavedListController extends AsyncNotifier<List<SavedItem>> {
  @override
  Future<List<SavedItem>> build() => ref.read(savedRepositoryProvider).list();

  Future<void> remove(String jobId) async {
    await ref.read(savedRepositoryProvider).remove(jobId);
    state = AsyncData([
      for (final i in state.value ?? <SavedItem>[])
        if (i.jobId != jobId) i,
    ]);
  }

  Future<void> setStatus(String jobId, String status) async {
    await ref.read(savedRepositoryProvider).setStatus(jobId, status);
    state = AsyncData([
      for (final i in state.value ?? <SavedItem>[])
        i.jobId == jobId ? i.withStatus(status) : i,
    ]);
  }
}

final savedListProvider =
    AsyncNotifierProvider.autoDispose<SavedListController, List<SavedItem>>(
      SavedListController.new,
    );
