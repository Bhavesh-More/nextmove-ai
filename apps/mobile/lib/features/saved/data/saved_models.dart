import 'package:json_annotation/json_annotation.dart';

import '../../jobs/data/job_models.dart';

part 'saved_models.g.dart';

@JsonSerializable(fieldRename: FieldRename.snake)
class SavedItem {
  SavedItem({
    required this.jobId,
    required this.status,
    required this.savedAt,
    required this.job,
    required this.match,
  });
  factory SavedItem.fromJson(Map<String, dynamic> json) =>
      _$SavedItemFromJson(json);
  Map<String, dynamic> toJson() => _$SavedItemToJson(this);
  final String jobId;
  final String status;
  final DateTime savedAt;
  final JobListItem job;
  final Match match;

  SavedItem withStatus(String s) => SavedItem(
    jobId: jobId,
    status: s,
    savedAt: savedAt,
    job: job,
    match: match,
  );
}

const savedStatuses = ['saved', 'applied', 'interviewing', 'offer', 'rejected'];
