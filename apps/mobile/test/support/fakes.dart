import 'dart:async';
import 'dart:typed_data';

import 'package:nextmove_mobile/core/network/api_client.dart';
import 'package:nextmove_mobile/features/agent/data/agent_models.dart';
import 'package:nextmove_mobile/features/agent/data/agent_repository.dart';
import 'package:nextmove_mobile/features/jobs/data/job_models.dart';
import 'package:nextmove_mobile/features/jobs/data/jobs_repository.dart';
import 'package:nextmove_mobile/features/profile/data/profile_models.dart';
import 'package:nextmove_mobile/features/profile/data/profile_repository.dart';
import 'package:nextmove_mobile/features/resume/data/resume_models.dart';
import 'package:nextmove_mobile/features/resume/data/resume_repository.dart';
import 'package:nextmove_mobile/features/saved/data/saved_models.dart';
import 'package:nextmove_mobile/features/saved/data/saved_repository.dart';

JobListItem job({
  String id = 'job-1',
  String title = 'Backend Engineer',
  String company = 'Northwind Demo Labs',
  int? score = 82,
  bool excluded = false,
  List<String> skills = const ['python', 'fastapi'],
}) => JobListItem(
  id: id,
  title: title,
  company: company,
  locationRaw: 'Pune, India',
  city: 'Pune',
  workMode: 'hybrid',
  employmentType: 'full_time',
  requiredSkills: skills,
  isDemo: true,
  snippet: 'Build the APIs behind the product.',
  matchScore: score,
  excluded: excluded,
);

Match match({String jobId = 'job-1', bool excluded = false}) => Match(
  jobId: jobId,
  overallScore: excluded ? 0 : 82,
  skillsScore: 90,
  experienceScore: 80,
  preferenceScore: 70,
  matchedSkills: ['python'],
  missingSkills: ['fastapi'],
  unverifiedSkills: ['docker'],
  strengths: [
    EvidenceItem(
      text: 'Has required skill: python',
      evidence: 'profile.skills + job.required_skills: python',
    ),
  ],
  gaps: [
    EvidenceItem(
      text: 'Required skill not found on profile: fastapi',
      evidence: 'job.required_skills: fastapi',
    ),
  ],
  uncertainties: [
    EvidenceItem(
      text: 'docker is mentioned in your resume text but not listed as a skill',
      evidence: 'resume/profile text mentions: docker',
    ),
  ],
  excluded: excluded,
  exclusionReasons: excluded ? ['Excluded company: Northwind Demo Labs'] : [],
  explanation: [
    ExplanationLine(
      kind: 'confirmed',
      text: 'Confirmed matching skills: python',
      evidence: ['profile.skills + job.required_skills: python'],
    ),
    ExplanationLine(
      kind: 'unverified',
      text: 'docker appears in your resume text but is not a confirmed skill',
      evidence: ['resume/profile text mentions: docker'],
    ),
    ExplanationLine(
      kind: 'missing',
      text: 'Missing required skill: fastapi',
      evidence: ['job.required_skills: fastapi'],
    ),
  ],
);

class FakeJobsRepository implements JobsRepository {
  FakeJobsRepository({
    this.pages = const {},
    this.detailError,
    this.matchError,
    this.searchError,
    JobDetail? detail,
    Match? matchResult,
    this.recs = const [],
  }) : _detail = detail,
       _match = matchResult;
  final Map<int, List<JobListItem>> pages;
  int total = 0;
  Object? searchError;
  Object? detailError;
  Object? matchError;
  final JobDetail? _detail;
  final Match? _match;
  final List<RecommendationItem> recs;
  Object? recsError;
  final List<JobQuery> queries = [];

  @override
  Future<JobListResponse> search(JobQuery q) async {
    queries.add(q);
    if (searchError != null) {
      final e = searchError!;
      searchError = null;
      throw e;
    }
    final items = pages[q.page] ?? const [];
    return JobListResponse(
      items: items,
      total: total == 0 ? items.length : total,
      page: q.page,
      pageSize: q.pageSize,
    );
  }

  @override
  Future<JobDetail> detail(String id) async {
    if (detailError != null) throw detailError!;
    return _detail!;
  }

  @override
  Future<Match> match(String id) async {
    if (matchError != null) throw matchError!;
    return _match!;
  }

  @override
  Future<RecommendationPage> recommendations({int pageSize = 5}) async {
    if (recsError != null) throw recsError!;
    return RecommendationPage(items: recs, total: recs.length);
  }
}

class FakeSavedRepository implements SavedRepository {
  FakeSavedRepository([List<SavedItem>? items]) : items = items ?? [];
  final List<SavedItem> items;
  Object? listError;
  Object? saveError;
  final List<String> saved = [];
  final List<String> removed = [];
  final Map<String, String> statuses = {};

  @override
  Future<List<SavedItem>> list() async {
    if (listError != null) {
      final e = listError!;
      listError = null;
      throw e;
    }
    return List.of(items);
  }

  @override
  Future<void> save(String jobId) async {
    if (saveError != null) throw saveError!;
    saved.add(jobId);
  }

  @override
  Future<void> remove(String jobId) async => removed.add(jobId);

  @override
  Future<void> setStatus(String jobId, String status) async =>
      statuses[jobId] = status;
}

class FakeProfileRepository implements ProfileRepository {
  FakeProfileRepository({Profile? profile, Preferences? prefs})
    : _profile = profile ?? Profile(),
      _prefs = prefs ?? Preferences();
  Profile _profile;
  final Preferences _prefs;
  Object? loadError;
  Object? saveError;
  Profile? savedProfile;
  Map<String, Object?>? savedPrefs;
  List<PreferenceResult> prefResults = [];

  @override
  Future<Profile> profile() async {
    if (loadError != null) {
      final e = loadError!;
      loadError = null;
      throw e;
    }
    return _profile;
  }

  @override
  Future<void> saveProfile(Profile p) async {
    if (saveError != null) throw saveError!;
    savedProfile = p;
    _profile = p;
  }

  @override
  Future<Preferences> preferences() async => _prefs;

  @override
  Future<List<PreferenceResult>> savePreferences(
    Map<String, Object?> prefs,
  ) async {
    savedPrefs = prefs;
    return prefResults.isEmpty
        ? [for (final k in prefs.keys) PreferenceResult(key: k, applied: true)]
        : prefResults;
  }
}

class FakeResumeRepository implements ResumeRepository {
  FakeResumeRepository([List<ResumeItem>? items]) : items = items ?? [];
  final List<ResumeItem> items;
  Object? uploadError;
  final List<String> uploads = [];

  @override
  Future<List<ResumeItem>> list() async => List.of(items);

  @override
  Future<ResumeItem> upload(String filename, Uint8List bytes) async {
    if (uploadError != null) throw uploadError!;
    uploads.add(filename);
    final r = ResumeItem(
      id: 'r${items.length + 1}',
      filename: filename,
      status: 'pending',
      sizeBytes: bytes.length,
      createdAt: DateTime(2026),
    );
    items.add(r);
    return r;
  }
}

class FakeResumePicker implements ResumePicker {
  FakeResumePicker(this.file);
  PickedResume? file;
  @override
  Future<PickedResume?> pick() async => file;
}

class FakeAgentRepository implements AgentRepository {
  FakeAgentRepository({this.threadList = const [], this.details = const {}});
  List<ThreadSummary> threadList;
  final Map<String, ThreadDetail> details;
  AgentTurn Function(String content)? responder;
  Object? sendError;
  Object? threadsError;
  final List<String> sent = [];
  int created = 0;
  Completer<void>? gate;

  @override
  Future<List<ThreadSummary>> threads() async {
    if (threadsError != null) throw threadsError!;
    return threadList;
  }

  @override
  Future<ThreadDetail> thread(String id) async => details[id]!;

  @override
  Future<ThreadSummary> createThread() async {
    created++;
    return ThreadSummary(id: 'new-$created', title: 'New conversation');
  }

  @override
  Future<AgentTurn> send(String threadId, String content) async {
    sent.add(content);
    if (gate != null) await gate!.future;
    if (sendError != null) throw sendError!;
    return responder!(content);
  }
}

ApiException apiError(String code, String message, {int status = 500}) =>
    ApiException(status, code, message);
