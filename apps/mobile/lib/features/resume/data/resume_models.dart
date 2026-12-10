import 'package:json_annotation/json_annotation.dart';

part 'resume_models.g.dart';

@JsonSerializable(fieldRename: FieldRename.snake)
class ResumeItem {
  ResumeItem({
    required this.id,
    required this.filename,
    required this.status,
    this.error,
    required this.sizeBytes,
    this.factCount = 0,
    required this.createdAt,
  });
  factory ResumeItem.fromJson(Map<String, dynamic> json) =>
      _$ResumeItemFromJson(json);
  Map<String, dynamic> toJson() => _$ResumeItemToJson(this);

  final String id;
  final String filename;
  final String status;
  final String? error;
  final int sizeBytes;
  final int factCount;
  final DateTime createdAt;

  bool get isParsed => status == 'parsed';
  bool get isFailed => status == 'failed';
  bool get isProcessing => status == 'pending' || status == 'processing';
}
