import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:flutter_riverpod/misc.dart' show Override;
import 'package:flutter_test/flutter_test.dart';
import 'package:nextmove_mobile/features/agent/data/agent_models.dart';
import 'package:nextmove_mobile/features/agent/data/agent_repository.dart';
import 'package:nextmove_mobile/features/dashboard/presentation/dashboard_screen.dart';
import 'package:nextmove_mobile/features/jobs/data/job_models.dart';
import 'package:nextmove_mobile/features/jobs/data/jobs_repository.dart';
import 'package:nextmove_mobile/features/profile/data/profile_models.dart';
import 'package:nextmove_mobile/features/profile/data/profile_repository.dart';
import 'package:nextmove_mobile/features/profile/presentation/profile_screen.dart';
import 'package:nextmove_mobile/features/resume/data/resume_models.dart';
import 'package:nextmove_mobile/features/resume/data/resume_repository.dart';
import 'package:nextmove_mobile/features/resume/presentation/resume_screen.dart';
import 'package:nextmove_mobile/features/saved/data/saved_models.dart';
import 'package:nextmove_mobile/features/saved/data/saved_repository.dart';

import '../support/fakes.dart';
import '../support/harness.dart';

Profile sampleProfile() => Profile(
  headline: 'Aspiring backend engineer',
  location: 'Pune',
  experienceLevel: 'junior',
  careerInterests: ['backend', 'ml'],
  skills: [
    Skill(name: 'Python'),
    Skill(name: 'SQL', source: 'resume'),
  ],
  experience: [
    ExperienceEntry(
      company: 'Acme Labs',
      title: 'Backend Intern',
      dates: 'Jun 2024',
      description: 'Built APIs',
    ),
  ],
  education: [EducationEntry(institution: 'Pune University', degree: 'B.Tech')],
);

Preferences samplePrefs() => Preferences(
  items: [
    Preference(key: 'work_modes', value: ['remote'], explicit: true),
    Preference(
      key: 'salary_min',
      value: 900000,
      explicit: false,
      source: 'agent',
      confidence: 0.6,
    ),
  ],
);

void main() {
  group('ProfileScreen', () {
    testWidgets('loads profile and preferences, marks inferred ones', (
      t,
    ) async {
      final repo = FakeProfileRepository(
        profile: sampleProfile(),
        prefs: samplePrefs(),
      );
      await pumpApp(
        t,
        const ProfileScreen(),
        overrides: [profileRepositoryProvider.overrideWithValue(repo)],
      );
      await t.pumpAndSettle();
      expect(find.widgetWithText(TextFormField, 'Headline'), findsOneWidget);
      expect(find.text('Aspiring backend engineer'), findsOneWidget);
      expect(find.text('backend, ml'), findsOneWidget);
      expect(find.text('Python, SQL'), findsOneWidget);
      await t.scrollUntilVisible(
        find.textContaining('Acme Labs'),
        300,
        scrollable: find.byType(Scrollable).first,
      );
      await t.scrollUntilVisible(
        find.textContaining('Inferred by the agent'),
        300,
        scrollable: find.byType(Scrollable).first,
      );
    });

    testWidgets('saves edits as arrays and keeps experience/education', (
      t,
    ) async {
      final repo = FakeProfileRepository(
        profile: sampleProfile(),
        prefs: samplePrefs(),
      );
      await pumpApp(
        t,
        const ProfileScreen(),
        overrides: [profileRepositoryProvider.overrideWithValue(repo)],
      );
      await t.pumpAndSettle();
      await t.enterText(
        find.widgetWithText(TextFormField, 'Career interests'),
        'data, ml , ',
      );
      await t.enterText(
        find.widgetWithText(TextFormField, 'Skills'),
        'Python, Go',
      );
      await t.scrollUntilVisible(
        find.text('Save profile'),
        300,
        scrollable: find.byType(Scrollable).first,
      );
      await t.tap(find.text('Save profile'));
      await t.pumpAndSettle();
      final saved = repo.savedProfile!;
      expect(saved.careerInterests, ['data', 'ml']);
      expect(saved.skills.map((s) => s.name), ['Python', 'Go']);
      expect(saved.experience.single.company, 'Acme Labs');
      expect(saved.education.single.institution, 'Pune University');
      expect(find.text('Profile saved'), findsOneWidget);
    });

    testWidgets('server errors on save are shown', (t) async {
      final repo = FakeProfileRepository(profile: sampleProfile())
        ..saveError = apiError(
          'validation_error',
          'Request validation failed',
          status: 422,
        );
      await pumpApp(
        t,
        const ProfileScreen(),
        overrides: [profileRepositoryProvider.overrideWithValue(repo)],
      );
      await t.pumpAndSettle();
      await t.scrollUntilVisible(
        find.text('Save profile'),
        300,
        scrollable: find.byType(Scrollable).first,
      );
      await t.tap(find.text('Save profile'));
      await t.pumpAndSettle();
      expect(find.textContaining('validation failed'), findsOneWidget);
    });

    testWidgets('saves preferences and reports ones that were not applied', (
      t,
    ) async {
      final repo =
          FakeProfileRepository(profile: sampleProfile(), prefs: samplePrefs())
            ..prefResults = [
              PreferenceResult(key: 'work_modes', applied: true),
              PreferenceResult(
                key: 'salary_min',
                applied: false,
                reason: 'Invalid value for salary_min',
              ),
            ];
      await pumpApp(
        t,
        const ProfileScreen(),
        overrides: [profileRepositoryProvider.overrideWithValue(repo)],
      );
      await t.pumpAndSettle();
      await t.scrollUntilVisible(
        find.text('Hybrid'),
        300,
        scrollable: find.byType(Scrollable).first,
      );
      await t.tap(find.text('Hybrid'));
      await t.enterText(
        find.widgetWithText(TextFormField, 'Excluded companies'),
        'Acme, Globex',
      );
      await t.scrollUntilVisible(
        find.text('Save preferences'),
        300,
        scrollable: find.byType(Scrollable).first,
      );
      await t.tap(find.text('Save preferences'));
      await t.pumpAndSettle();
      expect(repo.savedPrefs!['work_modes'], ['remote', 'hybrid']);
      expect(repo.savedPrefs!['excluded_companies'], ['Acme', 'Globex']);
      expect(repo.savedPrefs!['salary_min'], 900000);
      expect(
        find.textContaining('Invalid value for salary_min'),
        findsOneWidget,
      );
    });

    testWidgets('load failure shows an error with retry', (t) async {
      final repo = FakeProfileRepository(profile: sampleProfile())
        ..loadError = apiError('internal_error', 'Internal server error');
      await pumpApp(
        t,
        const ProfileScreen(),
        overrides: [profileRepositoryProvider.overrideWithValue(repo)],
      );
      await t.pumpAndSettle();
      expect(find.textContaining('Internal server error'), findsOneWidget);
      await t.tap(find.text('Try again'));
      await t.pumpAndSettle();
      expect(find.widgetWithText(TextFormField, 'Headline'), findsOneWidget);
    });
  });

  group('ResumeScreen', () {
    PickedResume pdf({int size = 1000}) =>
        PickedResume(name: 'cv.pdf', bytes: Uint8List(size));

    testWidgets(
      'lists resumes with statuses and failure reasons; empty state',
      (t) async {
        final repo = FakeResumeRepository([
          ResumeItem(
            id: 'r1',
            filename: 'cv.pdf',
            status: 'parsed',
            sizeBytes: 2048,
            factCount: 12,
            createdAt: DateTime(2026),
          ),
          ResumeItem(
            id: 'r2',
            filename: 'old.pdf',
            status: 'failed',
            error: 'PDF contains no extractable text',
            sizeBytes: 100,
            createdAt: DateTime(2026),
          ),
          ResumeItem(
            id: 'r3',
            filename: 'new.pdf',
            status: 'pending',
            sizeBytes: 100,
            createdAt: DateTime(2026),
          ),
        ]);
        await pumpApp(
          t,
          const ResumeScreen(),
          overrides: [
            resumeRepositoryProvider.overrideWithValue(repo),
            resumePickerProvider.overrideWithValue(FakeResumePicker(null)),
          ],
        );
        await t.pump();
        await t.pump(const Duration(milliseconds: 50));
        expect(find.text('cv.pdf'), findsOneWidget);
        expect(find.text('Parsed'), findsOneWidget);
        expect(find.textContaining('no extractable text'), findsOneWidget);
        expect(find.text('Processing…'), findsOneWidget);
      },
    );

    testWidgets('uploads a valid PDF and refreshes', (t) async {
      final repo = FakeResumeRepository();
      await pumpApp(
        t,
        const ResumeScreen(),
        overrides: [
          resumeRepositoryProvider.overrideWithValue(repo),
          resumePickerProvider.overrideWithValue(FakeResumePicker(pdf())),
        ],
      );
      await t.pumpAndSettle();
      expect(find.textContaining('No resumes yet'), findsOneWidget);
      await t.tap(find.text('Choose PDF'));
      await t.pump();
      await t.pump(const Duration(milliseconds: 50));
      expect(repo.uploads, ['cv.pdf']);
      expect(find.text('cv.pdf'), findsOneWidget);
    });

    testWidgets('rejects non-PDF and oversized files before uploading', (
      t,
    ) async {
      final repo = FakeResumeRepository();
      final picker = FakeResumePicker(
        PickedResume(name: 'notes.docx', bytes: Uint8List(10)),
      );
      await pumpApp(
        t,
        const ResumeScreen(),
        overrides: [
          resumeRepositoryProvider.overrideWithValue(repo),
          resumePickerProvider.overrideWithValue(picker),
        ],
      );
      await t.pumpAndSettle();
      await t.tap(find.text('Choose PDF'));
      await t.pumpAndSettle();
      expect(find.textContaining('Only PDF'), findsOneWidget);
      picker.file = PickedResume(
        name: 'big.pdf',
        bytes: Uint8List(11 * 1024 * 1024),
      );
      await t.tap(find.text('Choose PDF'));
      await t.pumpAndSettle();
      expect(find.text('Resume must be 10 MB or smaller.'), findsOneWidget);
      expect(repo.uploads, isEmpty);
    });

    testWidgets('shows the server rejection message', (t) async {
      final repo = FakeResumeRepository()
        ..uploadError = apiError(
          'unsupported_media_type',
          'File content is not a PDF',
          status: 415,
        );
      await pumpApp(
        t,
        const ResumeScreen(),
        overrides: [
          resumeRepositoryProvider.overrideWithValue(repo),
          resumePickerProvider.overrideWithValue(FakeResumePicker(pdf())),
        ],
      );
      await t.pumpAndSettle();
      await t.tap(find.text('Choose PDF'));
      await t.pumpAndSettle();
      expect(find.textContaining('not a PDF'), findsOneWidget);
    });
  });

  group('DashboardScreen', () {
    RecommendationItem rec(String id, String title, List<String> missing) =>
        RecommendationItem(
          job: job(id: id, title: title),
          match: Match(
            jobId: id,
            overallScore: 77,
            skillsScore: 70,
            experienceScore: 70,
            preferenceScore: 70,
            missingSkills: missing,
          ),
        );

    List<Override> overrides({
      FakeJobsRepository? jobs,
      FakeProfileRepository? profile,
      FakeSavedRepository? saved,
      FakeAgentRepository? agent,
    }) => [
      jobsRepositoryProvider.overrideWithValue(
        jobs ??
            FakeJobsRepository(
              recs: [
                rec('a', 'Backend Engineer', ['kubernetes', 'go']),
                rec('b', 'API Engineer', ['kubernetes']),
              ],
            ),
      ),
      profileRepositoryProvider.overrideWithValue(
        profile ?? FakeProfileRepository(profile: sampleProfile()),
      ),
      savedRepositoryProvider.overrideWithValue(
        saved ??
            FakeSavedRepository([
              SavedItem(
                jobId: 'x',
                status: 'saved',
                savedAt: DateTime(2026),
                job: job(),
                match: match(),
              ),
              SavedItem(
                jobId: 'y',
                status: 'saved',
                savedAt: DateTime(2026),
                job: job(id: 'y'),
                match: match(),
              ),
            ]),
      ),
      agentRepositoryProvider.overrideWithValue(
        agent ??
            FakeAgentRepository(
              threadList: [ThreadSummary(id: 't1', title: 'Flutter jobs')],
            ),
      ),
    ];

    testWidgets(
      'summarises the candidate, recommendations, saved count, activity and skill gaps',
      (t) async {
        await pumpApp(t, const DashboardScreen(), overrides: overrides());
        await t.pumpAndSettle();
        expect(find.text('Aspiring backend engineer'), findsOneWidget);
        expect(find.text('Backend Engineer'), findsOneWidget);
        expect(find.text('2'), findsWidgets); // saved count and kubernetes gap
        await t.scrollUntilVisible(
          find.text('Flutter jobs'),
          300,
          scrollable: find.byType(Scrollable).first,
        );
        await t.scrollUntilVisible(
          find.textContaining('kubernetes'),
          300,
          scrollable: find.byType(Scrollable).first,
        );
        expect(find.textContaining('kubernetes'), findsOneWidget);
      },
    );

    testWidgets('one failing section does not blank the dashboard', (t) async {
      final jobs = FakeJobsRepository()
        ..recsError = apiError('internal_error', 'Internal server error');
      await pumpApp(
        t,
        const DashboardScreen(),
        overrides: overrides(jobs: jobs),
      );
      await t.pumpAndSettle();
      expect(find.text('Aspiring backend engineer'), findsOneWidget);
      expect(find.textContaining('Internal server error'), findsOneWidget);
    });

    testWidgets('new users are guided to complete their profile', (t) async {
      await pumpApp(
        t,
        const DashboardScreen(),
        overrides: overrides(
          profile: FakeProfileRepository(),
          jobs: FakeJobsRepository(),
          saved: FakeSavedRepository(),
          agent: FakeAgentRepository(),
        ),
      );
      await t.pumpAndSettle();
      expect(find.textContaining('Complete your profile'), findsOneWidget);
      await t.scrollUntilVisible(
        find.textContaining('No agent activity yet'),
        300,
        scrollable: find.byType(Scrollable).first,
      );
    });
  });
}
