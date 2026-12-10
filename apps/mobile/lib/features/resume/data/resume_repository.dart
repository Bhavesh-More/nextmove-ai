import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:file_picker/file_picker.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/providers.dart';
import 'resume_models.dart';

abstract class ResumeRepository {
  Future<List<ResumeItem>> list();
  Future<ResumeItem> upload(String filename, Uint8List bytes);
}

class ApiResumeRepository implements ResumeRepository {
  ApiResumeRepository(this._api);
  final ApiClient _api;

  @override
  Future<List<ResumeItem>> list() async {
    final data = await _api.get('/api/v1/resumes') as Map<String, dynamic>;
    return [
      for (final r in data['items'] as List)
        ResumeItem.fromJson(r as Map<String, dynamic>),
    ];
  }

  @override
  Future<ResumeItem> upload(String filename, Uint8List bytes) async {
    final form = FormData.fromMap({
      'file': MultipartFile.fromBytes(
        bytes,
        filename: filename,
        contentType: DioMediaType('application', 'pdf'),
      ),
    });
    return ResumeItem.fromJson(
      await _api.post('/api/v1/resumes', body: form) as Map<String, dynamic>,
    );
  }
}

class PickedResume {
  PickedResume({required this.name, required this.bytes});
  final String name;
  final Uint8List bytes;
}

abstract class ResumePicker {
  Future<PickedResume?> pick();
}

class FilePickerResumePicker implements ResumePicker {
  @override
  Future<PickedResume?> pick() async {
    final f = await FilePicker.pickFile(
      type: FileType.custom,
      allowedExtensions: ['pdf'],
    );
    if (f == null) return null;
    return PickedResume(name: f.name, bytes: await f.readAsBytes());
  }
}

final resumeRepositoryProvider = Provider<ResumeRepository>(
  (ref) => ApiResumeRepository(ref.watch(apiClientProvider)),
);
final resumePickerProvider = Provider<ResumePicker>(
  (ref) => FilePickerResumePicker(),
);
final resumePollIntervalProvider = Provider<Duration?>(
  (ref) => const Duration(seconds: 3),
);
