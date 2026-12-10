import 'package:json_annotation/json_annotation.dart';

part 'job_models.g.dart';

@JsonSerializable(fieldRename: FieldRename.snake)
class JobListItem {
  JobListItem({
    required this.id,
    required this.title,
    required this.company,
    this.locationRaw,
    this.city,
    this.country,
    this.workMode = 'unknown',
    this.employmentType = 'unknown',
    this.seniority,
    this.experienceMinYears,
    this.experienceMaxYears,
    this.requiredSkills = const [],
    this.preferredSkills = const [],
    this.url,
    this.postedAt,
    this.isDemo = false,
    this.status = 'active',
    this.snippet = '',
    this.score,
    this.matchScore,
    this.excluded = false,
  });

  factory JobListItem.fromJson(Map<String, dynamic> json) =>
      _$JobListItemFromJson(json);
  Map<String, dynamic> toJson() => _$JobListItemToJson(this);

  final String id;
  final String title;
  final String company;
  final String? locationRaw;
  final String? city;
  final String? country;
  final String workMode;
  final String employmentType;
  final String? seniority;
  final int? experienceMinYears;
  final int? experienceMaxYears;
  final List<String> requiredSkills;
  final List<String> preferredSkills;
  final String? url;
  final DateTime? postedAt;
  final bool isDemo;
  final String status;
  final String snippet;
  final double? score;
  final int? matchScore;
  final bool excluded;
}

@JsonSerializable(fieldRename: FieldRename.snake)
class JobDetail extends JobListItem {
  JobDetail({
    required super.id,
    required super.title,
    required super.company,
    super.locationRaw,
    super.city,
    super.country,
    super.workMode,
    super.employmentType,
    super.seniority,
    super.experienceMinYears,
    super.experienceMaxYears,
    super.requiredSkills,
    super.preferredSkills,
    super.url,
    super.postedAt,
    super.isDemo,
    super.status,
    super.snippet,
    super.score,
    super.matchScore,
    super.excluded,
    required this.description,
  });

  factory JobDetail.fromJson(Map<String, dynamic> json) =>
      _$JobDetailFromJson(json);
  @override
  Map<String, dynamic> toJson() => _$JobDetailToJson(this);

  final String description;
}

@JsonSerializable(fieldRename: FieldRename.snake)
class JobListResponse {
  JobListResponse({
    required this.items,
    required this.total,
    required this.page,
    required this.pageSize,
    this.latencyMs = 0,
  });
  factory JobListResponse.fromJson(Map<String, dynamic> json) =>
      _$JobListResponseFromJson(json);
  Map<String, dynamic> toJson() => _$JobListResponseToJson(this);

  final List<JobListItem> items;
  final int total;
  final int page;
  final int pageSize;
  final double latencyMs;

  int get pageCount => total == 0 ? 1 : (total / pageSize).ceil();
}

@JsonSerializable(fieldRename: FieldRename.snake)
class EvidenceItem {
  EvidenceItem({required this.text, required this.evidence});
  factory EvidenceItem.fromJson(Map<String, dynamic> json) =>
      _$EvidenceItemFromJson(json);
  Map<String, dynamic> toJson() => _$EvidenceItemToJson(this);
  final String text;
  final String evidence;
}

@JsonSerializable(fieldRename: FieldRename.snake)
class ExplanationLine {
  ExplanationLine({
    required this.kind,
    required this.text,
    this.evidence = const [],
  });
  factory ExplanationLine.fromJson(Map<String, dynamic> json) =>
      _$ExplanationLineFromJson(json);
  Map<String, dynamic> toJson() => _$ExplanationLineToJson(this);
  final String kind; // confirmed | unverified | missing | inferred | excluded
  final String text;
  final List<String> evidence;
}

@JsonSerializable(fieldRename: FieldRename.snake)
class Match {
  Match({
    required this.jobId,
    required this.overallScore,
    required this.skillsScore,
    required this.experienceScore,
    required this.preferenceScore,
    this.matchedSkills = const [],
    this.missingSkills = const [],
    this.unverifiedSkills = const [],
    this.strengths = const [],
    this.gaps = const [],
    this.uncertainties = const [],
    this.excluded = false,
    this.exclusionReasons = const [],
    this.explanation = const [],
  });
  factory Match.fromJson(Map<String, dynamic> json) => _$MatchFromJson(json);
  Map<String, dynamic> toJson() => _$MatchToJson(this);

  final String jobId;
  final int overallScore;
  final int skillsScore;
  final int experienceScore;
  final int preferenceScore;
  final List<String> matchedSkills;
  final List<String> missingSkills;
  final List<String> unverifiedSkills;
  final List<EvidenceItem> strengths;
  final List<EvidenceItem> gaps;
  final List<EvidenceItem> uncertainties;
  final bool excluded;
  final List<String> exclusionReasons;
  final List<ExplanationLine> explanation;
}

@JsonSerializable(fieldRename: FieldRename.snake)
class RecommendationItem {
  RecommendationItem({
    required this.job,
    required this.match,
    this.retrievalScore = 0,
  });
  factory RecommendationItem.fromJson(Map<String, dynamic> json) =>
      _$RecommendationItemFromJson(json);
  Map<String, dynamic> toJson() => _$RecommendationItemToJson(this);
  final JobListItem job;
  final Match match;
  final double retrievalScore;
}

@JsonSerializable(fieldRename: FieldRename.snake)
class RecommendationPage {
  RecommendationPage({required this.items, this.total = 0});
  factory RecommendationPage.fromJson(Map<String, dynamic> json) =>
      _$RecommendationPageFromJson(json);
  Map<String, dynamic> toJson() => _$RecommendationPageToJson(this);
  final List<RecommendationItem> items;
  final int total;
}
