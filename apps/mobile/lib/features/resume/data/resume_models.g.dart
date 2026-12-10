// GENERATED CODE - DO NOT MODIFY BY HAND

part of 'resume_models.dart';

// **************************************************************************
// JsonSerializableGenerator
// **************************************************************************

ResumeItem _$ResumeItemFromJson(Map<String, dynamic> json) => ResumeItem(
  id: json['id'] as String,
  filename: json['filename'] as String,
  status: json['status'] as String,
  error: json['error'] as String?,
  sizeBytes: (json['size_bytes'] as num).toInt(),
  factCount: (json['fact_count'] as num?)?.toInt() ?? 0,
  createdAt: DateTime.parse(json['created_at'] as String),
);

Map<String, dynamic> _$ResumeItemToJson(ResumeItem instance) =>
    <String, dynamic>{
      'id': instance.id,
      'filename': instance.filename,
      'status': instance.status,
      'error': instance.error,
      'size_bytes': instance.sizeBytes,
      'fact_count': instance.factCount,
      'created_at': instance.createdAt.toIso8601String(),
    };
