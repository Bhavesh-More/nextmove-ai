import 'package:flutter_test/flutter_test.dart';
import 'package:nextmove_mobile/features/agent/data/agent_models.dart';
import 'package:nextmove_mobile/features/jobs/data/job_models.dart';
import 'package:nextmove_mobile/features/profile/data/profile_models.dart';
import 'package:nextmove_mobile/features/resume/data/resume_models.dart';
import 'package:nextmove_mobile/features/saved/data/saved_models.dart';

// Payloads mirror the real FastAPI responses (see packages/api-client/openapi.json).
const jobJson = {
  'id': '11111111-1111-1111-1111-111111111111',
  'external_id': 'demo-001',
  'title': 'Backend Engineer',
  'company': 'Northwind Demo Labs',
  'location_raw': 'Pune, India',
  'city': 'Pune',
  'country': 'India',
  'work_mode': 'hybrid',
  'employment_type': 'full_time',
  'seniority': null,
  'experience_min_years': 0,
  'experience_max_years': 2,
  'salary_min': null,
  'salary_max': null,
  'salary_currency': null,
  'required_skills': ['python', 'fastapi'],
  'preferred_skills': ['kafka'],
  'url': 'https://demo.nextmove.invalid/jobs/demo-001',
  'posted_at': '2026-02-10T00:00:00Z',
  'first_seen_at': '2026-01-01T00:00:00Z',
  'is_demo': true,
  'status': 'active',
  'snippet': 'At Northwind you will build APIs.',
  'score': 0.0327,
  'keyword_rank': 1,
  'vector_rank': 2,
  'match_score': 82,
  'excluded': false,
};

const matchJson = {
  'job_id': '11111111-1111-1111-1111-111111111111',
  'overall_score': 82,
  'skills_score': 90,
  'experience_score': 80,
  'preference_score': 70,
  'seniority_score': 100,
  'role_score': 100,
  'location_score': 70,
  'work_mode_score': 70,
  'salary_score': 70,
  'matched_skills': ['python'],
  'missing_skills': ['fastapi'],
  'unverified_skills': ['docker'],
  'strengths': [
    {
      'text': 'Has required skill: python',
      'evidence': 'profile.skills + job.required_skills: python',
    },
  ],
  'gaps': [
    {
      'text': 'Required skill not found on profile: fastapi',
      'evidence': 'job.required_skills: fastapi',
    },
  ],
  'uncertainties': [
    {
      'text': 'docker is mentioned in your resume text',
      'evidence': 'resume/profile text mentions: docker',
    },
  ],
  'excluded': false,
  'exclusion_reasons': <String>[],
  'explanation': [
    {
      'kind': 'confirmed',
      'text': 'Confirmed matching skills: python',
      'evidence': ['profile.skills + job.required_skills: python'],
    },
  ],
};

void main() {
  test('JobListItem parses the list payload', () {
    final j = JobListItem.fromJson(jobJson);
    expect(j.title, 'Backend Engineer');
    expect(j.locationRaw, 'Pune, India');
    expect(j.requiredSkills, ['python', 'fastapi']);
    expect(j.matchScore, 82);
    expect(j.excluded, isFalse);
    expect(j.isDemo, isTrue);
    expect(j.postedAt, DateTime.utc(2026, 2, 10));
  });

  test('JobListResponse and JobDetail parse', () {
    final page = JobListResponse.fromJson({
      'items': [jobJson],
      'total': 25,
      'page': 1,
      'page_size': 10,
      'mode': 'hybrid',
      'latency_ms': 12.5,
    });
    expect(page.items.single.company, 'Northwind Demo Labs');
    expect(page.total, 25);
    expect(page.pageCount, 3);
    final d = JobDetail.fromJson({
      ...jobJson,
      'description': '[DEMONSTRATION LISTING]\nRequirements',
    });
    expect(d.description, startsWith('[DEMONSTRATION LISTING]'));
  });

  test('Match parses scores, evidence lists and explanation lines', () {
    final m = Match.fromJson(matchJson);
    expect(m.overallScore, 82);
    expect(m.missingSkills, ['fastapi']);
    expect(m.unverifiedSkills, ['docker']);
    expect(m.strengths.single.evidence, contains('job.required_skills'));
    expect(m.uncertainties.single.text, contains('docker'));
    expect(m.explanation.single.kind, 'confirmed');
    expect(m.explanation.single.evidence, isNotEmpty);
  });

  test('saved items and recommendations parse nested job + match', () {
    final s = SavedItem.fromJson({
      'job_id': jobJson['id'],
      'status': 'saved',
      'saved_at': '2026-01-01T00:00:00Z',
      'job': jobJson,
      'match': matchJson,
    });
    expect(s.job.title, 'Backend Engineer');
    expect(s.match.overallScore, 82);
    final r = RecommendationItem.fromJson({
      'job': jobJson,
      'match': matchJson,
      'retrieval_score': 0.03,
    });
    expect(r.match.skillsScore, 90);
  });

  test('Profile parses and serialises back to the PUT shape', () {
    final p = Profile.fromJson({
      'headline': 'Aspiring backend engineer',
      'summary': null,
      'location': 'Pune',
      'experience_level': 'junior',
      'career_interests': ['backend'],
      'skills': [
        {'name': 'Python', 'source': 'user'},
      ],
      'experience': [
        {
          'company': 'Acme',
          'title': 'Intern',
          'dates': null,
          'description': 'Built APIs',
        },
      ],
      'education': [
        {'institution': 'PU', 'degree': 'B.Tech', 'dates': '2021 - 2025'},
      ],
      'certifications': ['AWS CP'],
      'projects': ['Job Tracker'],
    });
    expect(p.skills.single.name, 'Python');
    final body = p.copyWith(careerInterests: ['ml']).toPutJson();
    expect(body['career_interests'], ['ml']);
    expect(body['skills'], [
      {'name': 'Python'},
    ]); // PUT shape has no `source`
    expect((body['experience'] as List).single['company'], 'Acme');
    expect(body['experience_level'], 'junior');
  });

  test('Preference list lookup helpers', () {
    final prefs = Preferences.fromJson({
      'items': [
        {
          'key': 'work_modes',
          'value': ['remote'],
          'explicit': true,
          'source': 'ui',
          'confidence': null,
          'created_at': 'x',
          'updated_at': 'x',
        },
        {
          'key': 'salary_min',
          'value': 900000,
          'explicit': false,
          'source': 'agent',
          'confidence': 0.6,
          'created_at': 'x',
          'updated_at': 'x',
        },
      ],
    });
    expect(prefs.stringList('work_modes'), ['remote']);
    expect(prefs.intValue('salary_min'), 900000);
    expect(prefs.inferredKeys, ['salary_min']);
    expect(prefs.stringList('excluded_companies'), isEmpty);
  });

  test('Resume parses status and error', () {
    final r = ResumeItem.fromJson({
      'id': 'r1',
      'filename': 'cv.pdf',
      'status': 'failed',
      'error': 'PDF contains no extractable text',
      'size_bytes': 2048,
      'fact_count': 0,
      'created_at': '2026-01-01T00:00:00Z',
    });
    expect(r.isFailed, isTrue);
    expect(r.error, contains('no extractable'));
    expect(
      ResumeItem.fromJson({
        'id': 'r',
        'filename': 'a',
        'status': 'pending',
        'error': null,
        'size_bytes': 1,
        'fact_count': 0,
        'created_at': '2026-01-01T00:00:00Z',
      }).isProcessing,
      isTrue,
    );
  });

  test('agent turn and thread messages parse tool traces honestly', () {
    final t = AgentTurn.fromJson({
      'message_id': 'm1',
      'reply': 'Found 2 roles.',
      'steps': 2,
      'usage': {'total_tokens': 40},
      'tool_calls': [
        {
          'tool': 'search_jobs',
          'ok': true,
          'error': null,
          'latency_ms': 12.0,
          'arguments': {'query': 'flutter'},
        },
        {
          'tool': 'save_job',
          'ok': false,
          'error': {'code': 'not_found', 'message': 'No job with that id'},
          'latency_ms': 3.0,
          'arguments': {},
        },
      ],
    });
    expect(t.toolCalls.first.ok, isTrue);
    expect(t.toolCalls.last.ok, isFalse);
    expect(t.toolCalls.last.errorCode, 'not_found');
    final d = ThreadDetail.fromJson({
      'id': 't1',
      'title': 'Flutter jobs',
      'created_at': 'x',
      'updated_at': 'y',
      'messages': [
        {
          'id': 'a',
          'role': 'user',
          'content': 'hi',
          'tool_calls': <Object>[],
          'created_at': 'x',
        },
        {
          'id': 'b',
          'role': 'assistant',
          'content': 'yo',
          'tool_calls': [
            {'tool': 'search_jobs', 'ok': true, 'error': null},
          ],
          'created_at': 'y',
        },
      ],
    });
    expect(d.messages.last.toolCalls.single.tool, 'search_jobs');
  });
}
