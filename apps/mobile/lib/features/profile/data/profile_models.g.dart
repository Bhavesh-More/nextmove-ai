// GENERATED CODE - DO NOT MODIFY BY HAND

part of 'profile_models.dart';

// **************************************************************************
// JsonSerializableGenerator
// **************************************************************************

Skill _$SkillFromJson(Map<String, dynamic> json) => Skill(
  name: json['name'] as String,
  source: json['source'] as String? ?? 'user',
);

Map<String, dynamic> _$SkillToJson(Skill instance) => <String, dynamic>{
  'name': instance.name,
  'source': instance.source,
};

ExperienceEntry _$ExperienceEntryFromJson(Map<String, dynamic> json) =>
    ExperienceEntry(
      company: json['company'] as String,
      title: json['title'] as String,
      dates: json['dates'] as String?,
      description: json['description'] as String? ?? '',
    );

Map<String, dynamic> _$ExperienceEntryToJson(ExperienceEntry instance) =>
    <String, dynamic>{
      'company': instance.company,
      'title': instance.title,
      'dates': instance.dates,
      'description': instance.description,
    };

EducationEntry _$EducationEntryFromJson(Map<String, dynamic> json) =>
    EducationEntry(
      institution: json['institution'] as String,
      degree: json['degree'] as String? ?? '',
      dates: json['dates'] as String?,
    );

Map<String, dynamic> _$EducationEntryToJson(EducationEntry instance) =>
    <String, dynamic>{
      'institution': instance.institution,
      'degree': instance.degree,
      'dates': instance.dates,
    };

Profile _$ProfileFromJson(Map<String, dynamic> json) => Profile(
  headline: json['headline'] as String?,
  summary: json['summary'] as String?,
  location: json['location'] as String?,
  experienceLevel: json['experience_level'] as String?,
  careerInterests:
      (json['career_interests'] as List<dynamic>?)
          ?.map((e) => e as String)
          .toList() ??
      const [],
  skills:
      (json['skills'] as List<dynamic>?)
          ?.map((e) => Skill.fromJson(e as Map<String, dynamic>))
          .toList() ??
      const [],
  experience:
      (json['experience'] as List<dynamic>?)
          ?.map((e) => ExperienceEntry.fromJson(e as Map<String, dynamic>))
          .toList() ??
      const [],
  education:
      (json['education'] as List<dynamic>?)
          ?.map((e) => EducationEntry.fromJson(e as Map<String, dynamic>))
          .toList() ??
      const [],
  certifications:
      (json['certifications'] as List<dynamic>?)
          ?.map((e) => e as String)
          .toList() ??
      const [],
  projects:
      (json['projects'] as List<dynamic>?)?.map((e) => e as String).toList() ??
      const [],
);

Preference _$PreferenceFromJson(Map<String, dynamic> json) => Preference(
  key: json['key'] as String,
  value: json['value'],
  explicit: json['explicit'] as bool,
  source: json['source'] as String? ?? 'ui',
  confidence: (json['confidence'] as num?)?.toDouble(),
);

Map<String, dynamic> _$PreferenceToJson(Preference instance) =>
    <String, dynamic>{
      'key': instance.key,
      'value': instance.value,
      'explicit': instance.explicit,
      'source': instance.source,
      'confidence': instance.confidence,
    };

Preferences _$PreferencesFromJson(Map<String, dynamic> json) => Preferences(
  items:
      (json['items'] as List<dynamic>?)
          ?.map((e) => Preference.fromJson(e as Map<String, dynamic>))
          .toList() ??
      const [],
);

Map<String, dynamic> _$PreferencesToJson(Preferences instance) =>
    <String, dynamic>{'items': instance.items};

PreferenceResult _$PreferenceResultFromJson(Map<String, dynamic> json) =>
    PreferenceResult(
      key: json['key'] as String,
      applied: json['applied'] as bool,
      reason: json['reason'] as String?,
    );
