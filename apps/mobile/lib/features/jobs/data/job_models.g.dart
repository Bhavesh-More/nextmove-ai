// GENERATED CODE - DO NOT MODIFY BY HAND

part of 'job_models.dart';

// **************************************************************************
// JsonSerializableGenerator
// **************************************************************************

JobListItem _$JobListItemFromJson(Map<String, dynamic> json) => JobListItem(
  id: json['id'] as String,
  title: json['title'] as String,
  company: json['company'] as String,
  locationRaw: json['location_raw'] as String?,
  city: json['city'] as String?,
  country: json['country'] as String?,
  workMode: json['work_mode'] as String? ?? 'unknown',
  employmentType: json['employment_type'] as String? ?? 'unknown',
  seniority: json['seniority'] as String?,
  experienceMinYears: (json['experience_min_years'] as num?)?.toInt(),
  experienceMaxYears: (json['experience_max_years'] as num?)?.toInt(),
  requiredSkills:
      (json['required_skills'] as List<dynamic>?)
          ?.map((e) => e as String)
          .toList() ??
      const [],
  preferredSkills:
      (json['preferred_skills'] as List<dynamic>?)
          ?.map((e) => e as String)
          .toList() ??
      const [],
  url: json['url'] as String?,
  postedAt: json['posted_at'] == null
      ? null
      : DateTime.parse(json['posted_at'] as String),
  isDemo: json['is_demo'] as bool? ?? false,
  status: json['status'] as String? ?? 'active',
  snippet: json['snippet'] as String? ?? '',
  score: (json['score'] as num?)?.toDouble(),
  matchScore: (json['match_score'] as num?)?.toInt(),
  excluded: json['excluded'] as bool? ?? false,
);

Map<String, dynamic> _$JobListItemToJson(JobListItem instance) =>
    <String, dynamic>{
      'id': instance.id,
      'title': instance.title,
      'company': instance.company,
      'location_raw': instance.locationRaw,
      'city': instance.city,
      'country': instance.country,
      'work_mode': instance.workMode,
      'employment_type': instance.employmentType,
      'seniority': instance.seniority,
      'experience_min_years': instance.experienceMinYears,
      'experience_max_years': instance.experienceMaxYears,
      'required_skills': instance.requiredSkills,
      'preferred_skills': instance.preferredSkills,
      'url': instance.url,
      'posted_at': instance.postedAt?.toIso8601String(),
      'is_demo': instance.isDemo,
      'status': instance.status,
      'snippet': instance.snippet,
      'score': instance.score,
      'match_score': instance.matchScore,
      'excluded': instance.excluded,
    };

JobDetail _$JobDetailFromJson(Map<String, dynamic> json) => JobDetail(
  id: json['id'] as String,
  title: json['title'] as String,
  company: json['company'] as String,
  locationRaw: json['location_raw'] as String?,
  city: json['city'] as String?,
  country: json['country'] as String?,
  workMode: json['work_mode'] as String? ?? 'unknown',
  employmentType: json['employment_type'] as String? ?? 'unknown',
  seniority: json['seniority'] as String?,
  experienceMinYears: (json['experience_min_years'] as num?)?.toInt(),
  experienceMaxYears: (json['experience_max_years'] as num?)?.toInt(),
  requiredSkills:
      (json['required_skills'] as List<dynamic>?)
          ?.map((e) => e as String)
          .toList() ??
      const [],
  preferredSkills:
      (json['preferred_skills'] as List<dynamic>?)
          ?.map((e) => e as String)
          .toList() ??
      const [],
  url: json['url'] as String?,
  postedAt: json['posted_at'] == null
      ? null
      : DateTime.parse(json['posted_at'] as String),
  isDemo: json['is_demo'] as bool? ?? false,
  status: json['status'] as String? ?? 'active',
  snippet: json['snippet'] as String? ?? '',
  score: (json['score'] as num?)?.toDouble(),
  matchScore: (json['match_score'] as num?)?.toInt(),
  excluded: json['excluded'] as bool? ?? false,
  description: json['description'] as String,
);

Map<String, dynamic> _$JobDetailToJson(JobDetail instance) => <String, dynamic>{
  'id': instance.id,
  'title': instance.title,
  'company': instance.company,
  'location_raw': instance.locationRaw,
  'city': instance.city,
  'country': instance.country,
  'work_mode': instance.workMode,
  'employment_type': instance.employmentType,
  'seniority': instance.seniority,
  'experience_min_years': instance.experienceMinYears,
  'experience_max_years': instance.experienceMaxYears,
  'required_skills': instance.requiredSkills,
  'preferred_skills': instance.preferredSkills,
  'url': instance.url,
  'posted_at': instance.postedAt?.toIso8601String(),
  'is_demo': instance.isDemo,
  'status': instance.status,
  'snippet': instance.snippet,
  'score': instance.score,
  'match_score': instance.matchScore,
  'excluded': instance.excluded,
  'description': instance.description,
};

JobListResponse _$JobListResponseFromJson(Map<String, dynamic> json) =>
    JobListResponse(
      items: (json['items'] as List<dynamic>)
          .map((e) => JobListItem.fromJson(e as Map<String, dynamic>))
          .toList(),
      total: (json['total'] as num).toInt(),
      page: (json['page'] as num).toInt(),
      pageSize: (json['page_size'] as num).toInt(),
      latencyMs: (json['latency_ms'] as num?)?.toDouble() ?? 0,
    );

Map<String, dynamic> _$JobListResponseToJson(JobListResponse instance) =>
    <String, dynamic>{
      'items': instance.items,
      'total': instance.total,
      'page': instance.page,
      'page_size': instance.pageSize,
      'latency_ms': instance.latencyMs,
    };

EvidenceItem _$EvidenceItemFromJson(Map<String, dynamic> json) => EvidenceItem(
  text: json['text'] as String,
  evidence: json['evidence'] as String,
);

Map<String, dynamic> _$EvidenceItemToJson(EvidenceItem instance) =>
    <String, dynamic>{'text': instance.text, 'evidence': instance.evidence};

ExplanationLine _$ExplanationLineFromJson(Map<String, dynamic> json) =>
    ExplanationLine(
      kind: json['kind'] as String,
      text: json['text'] as String,
      evidence:
          (json['evidence'] as List<dynamic>?)
              ?.map((e) => e as String)
              .toList() ??
          const [],
    );

Map<String, dynamic> _$ExplanationLineToJson(ExplanationLine instance) =>
    <String, dynamic>{
      'kind': instance.kind,
      'text': instance.text,
      'evidence': instance.evidence,
    };

Match _$MatchFromJson(Map<String, dynamic> json) => Match(
  jobId: json['job_id'] as String,
  overallScore: (json['overall_score'] as num).toInt(),
  skillsScore: (json['skills_score'] as num).toInt(),
  experienceScore: (json['experience_score'] as num).toInt(),
  preferenceScore: (json['preference_score'] as num).toInt(),
  matchedSkills:
      (json['matched_skills'] as List<dynamic>?)
          ?.map((e) => e as String)
          .toList() ??
      const [],
  missingSkills:
      (json['missing_skills'] as List<dynamic>?)
          ?.map((e) => e as String)
          .toList() ??
      const [],
  unverifiedSkills:
      (json['unverified_skills'] as List<dynamic>?)
          ?.map((e) => e as String)
          .toList() ??
      const [],
  strengths:
      (json['strengths'] as List<dynamic>?)
          ?.map((e) => EvidenceItem.fromJson(e as Map<String, dynamic>))
          .toList() ??
      const [],
  gaps:
      (json['gaps'] as List<dynamic>?)
          ?.map((e) => EvidenceItem.fromJson(e as Map<String, dynamic>))
          .toList() ??
      const [],
  uncertainties:
      (json['uncertainties'] as List<dynamic>?)
          ?.map((e) => EvidenceItem.fromJson(e as Map<String, dynamic>))
          .toList() ??
      const [],
  excluded: json['excluded'] as bool? ?? false,
  exclusionReasons:
      (json['exclusion_reasons'] as List<dynamic>?)
          ?.map((e) => e as String)
          .toList() ??
      const [],
  explanation:
      (json['explanation'] as List<dynamic>?)
          ?.map((e) => ExplanationLine.fromJson(e as Map<String, dynamic>))
          .toList() ??
      const [],
);

Map<String, dynamic> _$MatchToJson(Match instance) => <String, dynamic>{
  'job_id': instance.jobId,
  'overall_score': instance.overallScore,
  'skills_score': instance.skillsScore,
  'experience_score': instance.experienceScore,
  'preference_score': instance.preferenceScore,
  'matched_skills': instance.matchedSkills,
  'missing_skills': instance.missingSkills,
  'unverified_skills': instance.unverifiedSkills,
  'strengths': instance.strengths,
  'gaps': instance.gaps,
  'uncertainties': instance.uncertainties,
  'excluded': instance.excluded,
  'exclusion_reasons': instance.exclusionReasons,
  'explanation': instance.explanation,
};

RecommendationItem _$RecommendationItemFromJson(Map<String, dynamic> json) =>
    RecommendationItem(
      job: JobListItem.fromJson(json['job'] as Map<String, dynamic>),
      match: Match.fromJson(json['match'] as Map<String, dynamic>),
      retrievalScore: (json['retrieval_score'] as num?)?.toDouble() ?? 0,
    );

Map<String, dynamic> _$RecommendationItemToJson(RecommendationItem instance) =>
    <String, dynamic>{
      'job': instance.job,
      'match': instance.match,
      'retrieval_score': instance.retrievalScore,
    };

RecommendationPage _$RecommendationPageFromJson(Map<String, dynamic> json) =>
    RecommendationPage(
      items: (json['items'] as List<dynamic>)
          .map((e) => RecommendationItem.fromJson(e as Map<String, dynamic>))
          .toList(),
      total: (json['total'] as num?)?.toInt() ?? 0,
    );

Map<String, dynamic> _$RecommendationPageToJson(RecommendationPage instance) =>
    <String, dynamic>{'items': instance.items, 'total': instance.total};
