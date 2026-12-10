import 'package:json_annotation/json_annotation.dart';

part 'profile_models.g.dart';

@JsonSerializable(fieldRename: FieldRename.snake)
class Skill {
  Skill({required this.name, this.source = 'user'});
  factory Skill.fromJson(Map<String, dynamic> json) => _$SkillFromJson(json);
  Map<String, dynamic> toJson() => _$SkillToJson(this);
  final String name;
  final String source;
}

@JsonSerializable(fieldRename: FieldRename.snake)
class ExperienceEntry {
  ExperienceEntry({
    required this.company,
    required this.title,
    this.dates,
    this.description = '',
  });
  factory ExperienceEntry.fromJson(Map<String, dynamic> json) =>
      _$ExperienceEntryFromJson(json);
  Map<String, dynamic> toJson() => _$ExperienceEntryToJson(this);
  final String company;
  final String title;
  final String? dates;
  final String description;
}

@JsonSerializable(fieldRename: FieldRename.snake)
class EducationEntry {
  EducationEntry({required this.institution, this.degree = '', this.dates});
  factory EducationEntry.fromJson(Map<String, dynamic> json) =>
      _$EducationEntryFromJson(json);
  Map<String, dynamic> toJson() => _$EducationEntryToJson(this);
  final String institution;
  final String degree;
  final String? dates;
}

@JsonSerializable(fieldRename: FieldRename.snake, createToJson: false)
class Profile {
  Profile({
    this.headline,
    this.summary,
    this.location,
    this.experienceLevel,
    this.careerInterests = const [],
    this.skills = const [],
    this.experience = const [],
    this.education = const [],
    this.certifications = const [],
    this.projects = const [],
  });
  factory Profile.fromJson(Map<String, dynamic> json) =>
      _$ProfileFromJson(json);

  final String? headline;
  final String? summary;
  final String? location;
  final String? experienceLevel;
  final List<String> careerInterests;
  final List<Skill> skills;
  final List<ExperienceEntry> experience;
  final List<EducationEntry> education;
  final List<String> certifications;
  final List<String> projects;

  Profile copyWith({
    String? headline,
    String? location,
    String? experienceLevel,
    bool clearExperienceLevel = false,
    List<String>? careerInterests,
    List<Skill>? skills,
  }) => Profile(
    headline: headline ?? this.headline,
    summary: summary,
    location: location ?? this.location,
    experienceLevel: clearExperienceLevel
        ? null
        : (experienceLevel ?? this.experienceLevel),
    careerInterests: careerInterests ?? this.careerInterests,
    skills: skills ?? this.skills,
    experience: experience,
    education: education,
    certifications: certifications,
    projects: projects,
  );

  /// Shape of `PUT /api/v1/profile` (ProfileIn): skills carry only `name`.
  Map<String, dynamic> toPutJson() => {
    'headline': (headline ?? '').isEmpty ? null : headline,
    'summary': summary,
    'location': (location ?? '').isEmpty ? null : location,
    'experience_level': experienceLevel,
    'career_interests': careerInterests,
    'skills': [
      for (final s in skills) {'name': s.name},
    ],
    'experience': [for (final e in experience) e.toJson()],
    'education': [for (final e in education) e.toJson()],
    'certifications': certifications,
    'projects': projects,
  };
}

@JsonSerializable(fieldRename: FieldRename.snake)
class Preference {
  Preference({
    required this.key,
    required this.value,
    required this.explicit,
    this.source = 'ui',
    this.confidence,
  });
  factory Preference.fromJson(Map<String, dynamic> json) =>
      _$PreferenceFromJson(json);
  Map<String, dynamic> toJson() => _$PreferenceToJson(this);
  final String key;
  final dynamic value;
  final bool explicit;
  final String source;
  final double? confidence;
}

@JsonSerializable(fieldRename: FieldRename.snake)
class Preferences {
  Preferences({this.items = const []});
  factory Preferences.fromJson(Map<String, dynamic> json) =>
      _$PreferencesFromJson(json);
  Map<String, dynamic> toJson() => _$PreferencesToJson(this);
  final List<Preference> items;

  dynamic _value(String key) {
    for (final p in items) {
      if (p.key == key) return p.value;
    }
    return null;
  }

  List<String> stringList(String key) {
    final v = _value(key);
    return v is List ? v.map((e) => e.toString()).toList() : const [];
  }

  int? intValue(String key) {
    final v = _value(key);
    return v is num ? v.toInt() : null;
  }

  List<String> get inferredKeys => [
    for (final p in items)
      if (!p.explicit) p.key,
  ];
}

@JsonSerializable(fieldRename: FieldRename.snake, createToJson: false)
class PreferenceResult {
  PreferenceResult({required this.key, required this.applied, this.reason});
  factory PreferenceResult.fromJson(Map<String, dynamic> json) =>
      _$PreferenceResultFromJson(json);
  final String key;
  final bool applied;
  final String? reason;
}
