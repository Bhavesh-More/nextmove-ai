// GENERATED CODE - DO NOT MODIFY BY HAND

part of 'saved_models.dart';

// **************************************************************************
// JsonSerializableGenerator
// **************************************************************************

SavedItem _$SavedItemFromJson(Map<String, dynamic> json) => SavedItem(
  jobId: json['job_id'] as String,
  status: json['status'] as String,
  savedAt: DateTime.parse(json['saved_at'] as String),
  job: JobListItem.fromJson(json['job'] as Map<String, dynamic>),
  match: Match.fromJson(json['match'] as Map<String, dynamic>),
);

Map<String, dynamic> _$SavedItemToJson(SavedItem instance) => <String, dynamic>{
  'job_id': instance.jobId,
  'status': instance.status,
  'saved_at': instance.savedAt.toIso8601String(),
  'job': instance.job,
  'match': instance.match,
};
