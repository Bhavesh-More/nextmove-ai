import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/theme/tokens.dart';
import '../../../shared/widgets/state_views.dart';
import '../../../shared/widgets/widgets.dart';
import '../data/resume_models.dart';
import '../data/resume_repository.dart';

const _maxBytes = 10 * 1024 * 1024;
final resumesProvider = FutureProvider.autoDispose<List<ResumeItem>>(
  (ref) => ref.read(resumeRepositoryProvider).list(),
);

class ResumeScreen extends ConsumerStatefulWidget {
  const ResumeScreen({super.key});
  @override
  ConsumerState<ResumeScreen> createState() => _ResumeScreenState();
}

class _ResumeScreenState extends ConsumerState<ResumeScreen> {
  String? _error;
  bool _uploading = false;
  Timer? _poll;

  @override
  void dispose() {
    _poll?.cancel();
    super.dispose();
  }

  void _syncPolling(List<ResumeItem> items) {
    final interval = ref.read(resumePollIntervalProvider);
    final busy = items.any((r) => r.isProcessing);
    if (busy && interval != null && _poll == null) {
      _poll = Timer.periodic(interval, (_) => ref.invalidate(resumesProvider));
    } else if (!busy) {
      _poll?.cancel();
      _poll = null;
    }
  }

  Future<void> _pick() async {
    setState(() => _error = null);
    final file = await ref.read(resumePickerProvider).pick();
    if (file == null) return;
    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setState(() => _error = 'Only PDF files are supported.');
      return;
    }
    if (file.bytes.length > _maxBytes) {
      setState(() => _error = 'Resume must be 10 MB or smaller.');
      return;
    }
    setState(() => _uploading = true);
    try {
      await ref.read(resumeRepositoryProvider).upload(file.name, file.bytes);
      ref.invalidate(resumesProvider);
    } catch (e) {
      setState(() => _error = errorMessage(e));
    } finally {
      if (mounted) setState(() => _uploading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final list = ref.watch(resumesProvider);
    list.whenData(_syncPolling);
    return Scaffold(
      appBar: AppBar(title: const Text('Resume')),
      body: ListView(
        padding: const EdgeInsets.all(Tokens.pagePadding),
        children: [
          StickyCard(
            tone: CardTone.blush,
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Upload a PDF resume',
                  style: Theme.of(context).textTheme.titleLarge,
                ),
                const SizedBox(height: 8),
                const Text(
                  'We extract your skills, experience and education so matches use your real background. Max 10 MB.',
                ),
                const SizedBox(height: 12),
                PrimaryButton(
                  label: 'Choose PDF',
                  loading: _uploading,
                  onPressed: _pick,
                ),
                if (_error != null)
                  Padding(
                    padding: const EdgeInsets.only(top: 8),
                    child: Text(
                      _error!,
                      style: const TextStyle(
                        color: Tokens.terracotta,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ),
              ],
            ),
          ),
          const SizedBox(height: Tokens.s3),
          list.when(
            loading: () => const LoadingView(label: 'Loading resumes'),
            error: (e, _) => ErrorView(
              error: e,
              onRetry: () => ref.invalidate(resumesProvider),
            ),
            data: (items) => items.isEmpty
                ? const EmptyView(
                    title: 'No resumes yet',
                    hint: 'Upload a PDF above to get started.',
                  )
                : Column(
                    children: [
                      for (final r in items)
                        Padding(
                          padding: const EdgeInsets.only(bottom: 12),
                          child: _ResumeTile(r),
                        ),
                    ],
                  ),
          ),
        ],
      ),
    );
  }
}

class _ResumeTile extends StatelessWidget {
  const _ResumeTile(this.r);
  final ResumeItem r;
  @override
  Widget build(BuildContext context) {
    final (label, tone) = r.isParsed
        ? ('Parsed', CardTone.mint)
        : r.isFailed
        ? ('Failed', CardTone.plain)
        : ('Processing…', CardTone.yellow);
    return StickyCard(
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Wrap(
            crossAxisAlignment: WrapCrossAlignment.center,
            spacing: 8,
            children: [
              Text(r.filename, style: Theme.of(context).textTheme.titleSmall),
              TagPill(label, tone: tone),
            ],
          ),
          Text(
            '${(r.sizeBytes / 1024).round()} KB${r.isParsed ? ' · ${r.factCount} facts extracted' : ''}',
            style: Theme.of(context).textTheme.bodySmall,
          ),
          if (r.error != null)
            Padding(
              padding: const EdgeInsets.only(top: 8),
              child: Text(
                r.error!,
                style: const TextStyle(color: Tokens.terracotta),
              ),
            ),
        ],
      ),
    );
  }
}
