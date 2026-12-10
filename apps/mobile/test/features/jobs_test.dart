import 'package:flutter/material.dart';
import 'package:flutter_riverpod/misc.dart' show Override;
import 'package:flutter_test/flutter_test.dart';
import 'package:nextmove_mobile/features/jobs/data/job_models.dart';
import 'package:nextmove_mobile/features/jobs/data/jobs_repository.dart';
import 'package:nextmove_mobile/features/jobs/presentation/job_detail_screen.dart';
import 'package:nextmove_mobile/features/jobs/presentation/jobs_screen.dart';
import 'package:nextmove_mobile/features/saved/data/saved_repository.dart';

import '../support/fakes.dart';
import '../support/harness.dart';

List<Override> ov(FakeJobsRepository j, [FakeSavedRepository? s]) => [
  jobsRepositoryProvider.overrideWithValue(j),
  savedRepositoryProvider.overrideWithValue(s ?? FakeSavedRepository()),
];

void main() {
  group('JobsScreen', () {
    testWidgets('loads and shows cards with match score, demo label and tags', (
      t,
    ) async {
      final repo = FakeJobsRepository(
        pages: {
          1: [
            job(),
            job(
              id: 'job-2',
              title: 'Data Analyst',
              company: 'Lumen Demo Works',
              score: 41,
            ),
          ],
        },
      );
      await pumpApp(t, const JobsScreen(), overrides: ov(repo));
      expect(find.byType(CircularProgressIndicator), findsOneWidget);
      await t.pumpAndSettle();
      expect(find.text('Backend Engineer'), findsOneWidget);
      expect(find.textContaining('Northwind Demo Labs'), findsOneWidget);
      expect(
        find.bySemanticsLabel(RegExp('Match score: 82 out of 100')),
        findsOneWidget,
      );
      expect(find.text('demo listing'), findsWidgets);
      expect(find.text('python'), findsWidgets);
    });

    testWidgets('empty and error states, with retry', (t) async {
      final repo = FakeJobsRepository(
        searchError: apiError('internal_error', 'Internal server error'),
        pages: {
          1: [job()],
        },
      );
      await pumpApp(t, const JobsScreen(), overrides: ov(repo));
      await t.pumpAndSettle();
      expect(find.textContaining('Internal server error'), findsOneWidget);
      await t.tap(find.text('Try again'));
      await t.pumpAndSettle();
      expect(find.text('Backend Engineer'), findsOneWidget);
    });

    testWidgets('empty state', (t) async {
      final empty = FakeJobsRepository(pages: {1: []});
      await pumpApp(t, const JobsScreen(), overrides: ov(empty));
      await t.pumpAndSettle();
      expect(find.textContaining('No jobs match'), findsOneWidget);
    });

    testWidgets('searching sends the typed query', (t) async {
      final repo = FakeJobsRepository(
        pages: {
          1: [job()],
        },
      );
      await pumpApp(t, const JobsScreen(), overrides: ov(repo));
      await t.pumpAndSettle();
      await t.enterText(find.byType(SearchBar), 'react frontend');
      await t.testTextInput.receiveAction(TextInputAction.search);
      await t.pumpAndSettle();
      expect(repo.queries.last.q, 'react frontend');
      expect(repo.queries.last.page, 1);
    });

    testWidgets('filters sheet applies employment type, remote and sort', (
      t,
    ) async {
      final repo = FakeJobsRepository(
        pages: {
          1: [job()],
        },
      );
      await pumpApp(t, const JobsScreen(), overrides: ov(repo));
      await t.pumpAndSettle();
      await t.tap(find.byTooltip('Filters'));
      await t.pumpAndSettle();
      await t.tap(find.text('Internship'));
      await t.tap(find.text('Remote only'));
      await t.tap(find.text('Newest'));
      await t.tap(find.text('Apply filters'));
      await t.pumpAndSettle();
      final q = repo.queries.last;
      expect(q.employmentType, 'internship');
      expect(q.remoteOnly, isTrue);
      expect(q.sort, 'newest');
      expect(q.page, 1);
    });

    testWidgets('load more appends the next page', (t) async {
      final repo = FakeJobsRepository(
        pages: {
          1: [job()],
          2: [job(id: 'job-2', title: 'Second Role')],
        },
      )..total = 12;
      await pumpApp(t, const JobsScreen(), overrides: ov(repo));
      await t.pumpAndSettle();
      await t.scrollUntilVisible(
        find.text('Load more'),
        300,
        scrollable: find.byType(Scrollable).first,
      );
      await t.tap(find.text('Load more'));
      await t.pumpAndSettle();
      expect(repo.queries.last.page, 2);
      expect(find.text('Backend Engineer'), findsOneWidget);
      expect(find.text('Second Role'), findsOneWidget);
    });

    testWidgets('save toggles through the API and flags failures', (t) async {
      final saved = FakeSavedRepository();
      final repo = FakeJobsRepository(
        pages: {
          1: [job()],
        },
      );
      await pumpApp(t, const JobsScreen(), overrides: ov(repo, saved));
      await t.pumpAndSettle();
      await t.tap(find.text('Save job'));
      await t.pumpAndSettle();
      expect(saved.saved, ['job-1']);
      expect(find.text('Saved'), findsOneWidget);
      await t.tap(find.text('Saved'));
      await t.pumpAndSettle();
      expect(saved.removed, ['job-1']);
      expect(find.text('Save job'), findsOneWidget);

      saved.saveError = apiError('not_found', 'Job not found', status: 404);
      await t.tap(find.text('Save job'));
      await t.pumpAndSettle();
      expect(find.textContaining('Job not found'), findsOneWidget);
      expect(find.text('Save job'), findsOneWidget);
    });

    testWidgets('excluded jobs show the reason instead of a score', (t) async {
      final repo = FakeJobsRepository(
        pages: {
          1: [job(excluded: true, score: 0)],
        },
      );
      await pumpApp(t, const JobsScreen(), overrides: ov(repo));
      await t.pumpAndSettle();
      expect(
        find.textContaining('Excluded by your preferences'),
        findsOneWidget,
      );
      expect(find.bySemanticsLabel(RegExp('Match score')), findsNothing);
    });
  });

  group('JobDetailScreen', () {
    JobDetail detail() => JobDetail(
      id: 'job-1',
      title: 'Backend Engineer',
      company: 'Northwind Demo Labs',
      locationRaw: 'Pune, India',
      workMode: 'hybrid',
      employmentType: 'full_time',
      requiredSkills: ['python', 'fastapi'],
      preferredSkills: ['kafka'],
      isDemo: true,
      experienceMinYears: 0,
      experienceMaxYears: 0,
      description:
          '[DEMONSTRATION LISTING]\nRequirements\n<script>alert(1)</script>',
    );

    testWidgets(
      'shows the job, inert description, requirement tags and entry-level wording',
      (t) async {
        final repo = FakeJobsRepository(detail: detail(), matchResult: match());
        await pumpApp(
          t,
          const JobDetailScreen(jobId: 'job-1'),
          overrides: ov(repo),
        );
        await t.pumpAndSettle();
        expect(find.text('Backend Engineer'), findsWidgets);
        expect(
          find.textContaining('<script>alert(1)</script>'),
          findsOneWidget,
        ); // literal text
        expect(find.text('demo listing'), findsOneWidget);
        expect(find.textContaining('Entry level'), findsOneWidget);
        expect(find.text('kafka'), findsOneWidget);
      },
    );

    testWidgets(
      'match breakdown separates confirmed / unverified / missing with evidence and uncertainties',
      (t) async {
        final repo = FakeJobsRepository(detail: detail(), matchResult: match());
        await pumpApp(
          t,
          const JobDetailScreen(jobId: 'job-1'),
          overrides: ov(repo),
        );
        await t.pumpAndSettle();
        await t.scrollUntilVisible(
          find.text('Why this match'),
          300,
          scrollable: find.byType(Scrollable).first,
        );
        expect(
          find.bySemanticsLabel('Overall match: 82 out of 100'),
          findsOneWidget,
        );
        for (final k in ['Confirmed', 'Unverified', 'Missing']) {
          expect(find.text(k), findsWidgets);
        }
        expect(
          find.textContaining('profile.skills + job.required_skills: python'),
          findsWidgets,
        );
        await t.scrollUntilVisible(
          find.textContaining("What we're unsure about"),
          300,
          scrollable: find.byType(Scrollable).first,
        );
        expect(find.textContaining('not listed as a skill'), findsOneWidget);
      },
    );

    testWidgets('exclusions are explained instead of scored', (t) async {
      final repo = FakeJobsRepository(
        detail: detail(),
        matchResult: match(excluded: true),
      );
      await pumpApp(
        t,
        const JobDetailScreen(jobId: 'job-1'),
        overrides: ov(repo),
      );
      await t.pumpAndSettle();
      await t.scrollUntilVisible(
        find.textContaining('Excluded company'),
        300,
        scrollable: find.byType(Scrollable).first,
      );
      expect(find.bySemanticsLabel(RegExp('Overall match')), findsNothing);
    });

    testWidgets('a failing match call does not hide the job', (t) async {
      final repo = FakeJobsRepository(
        detail: detail(),
        matchError: apiError('internal_error', 'Internal server error'),
      );
      await pumpApp(
        t,
        const JobDetailScreen(jobId: 'job-1'),
        overrides: ov(repo),
      );
      await t.pumpAndSettle();
      expect(find.text('Backend Engineer'), findsWidgets);
      await t.scrollUntilVisible(
        find.textContaining('Internal server error'),
        300,
        scrollable: find.byType(Scrollable).first,
      );
    });

    testWidgets('unknown job shows an error with retry', (t) async {
      final repo = FakeJobsRepository(
        detailError: apiError('not_found', 'Job not found', status: 404),
      );
      await pumpApp(t, const JobDetailScreen(jobId: 'x'), overrides: ov(repo));
      await t.pumpAndSettle();
      expect(find.textContaining('Job not found'), findsOneWidget);
      expect(find.text('Try again'), findsOneWidget);
    });

    testWidgets('save from the detail screen', (t) async {
      final saved = FakeSavedRepository();
      final repo = FakeJobsRepository(detail: detail(), matchResult: match());
      await pumpApp(
        t,
        const JobDetailScreen(jobId: 'job-1'),
        overrides: ov(repo, saved),
      );
      await t.pumpAndSettle();
      await t.tap(find.text('Save job'));
      await t.pumpAndSettle();
      expect(saved.saved, ['job-1']);
      expect(find.text('Saved'), findsOneWidget);
    });
  });
}
