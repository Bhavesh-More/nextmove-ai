import 'package:flutter_riverpod/flutter_riverpod.dart';

import '../../../core/network/api_client.dart';
import '../../../core/providers.dart';
import 'job_models.dart';

class JobQuery {
  const JobQuery({
    this.q = '',
    this.location = '',
    this.employmentType,
    this.remoteOnly = false,
    this.sort = 'relevance',
    this.page = 1,
    this.pageSize = 10,
  });
  final String q;
  final String location;
  final String? employmentType;
  final bool remoteOnly;
  final String sort;
  final int page;
  final int pageSize;

  JobQuery copyWith({
    String? q,
    String? location,
    String? employmentType,
    bool clearEmployment = false,
    bool? remoteOnly,
    String? sort,
    int? page,
  }) => JobQuery(
    q: q ?? this.q,
    location: location ?? this.location,
    employmentType: clearEmployment
        ? null
        : (employmentType ?? this.employmentType),
    remoteOnly: remoteOnly ?? this.remoteOnly,
    sort: sort ?? this.sort,
    page: page ?? this.page,
    pageSize: pageSize,
  );

  int get activeFilters =>
      (employmentType != null ? 1 : 0) +
      (remoteOnly ? 1 : 0) +
      (sort != 'relevance' ? 1 : 0);
}

abstract class JobsRepository {
  Future<JobListResponse> search(JobQuery q);
  Future<JobDetail> detail(String id);
  Future<Match> match(String id);
  Future<RecommendationPage> recommendations({int pageSize = 5});
}

class ApiJobsRepository implements JobsRepository {
  ApiJobsRepository(this._api);
  final ApiClient _api;

  @override
  Future<JobListResponse> search(JobQuery q) async => JobListResponse.fromJson(
    await _api.get(
          '/api/v1/jobs',
          query: {
            'q': q.q,
            'location': q.location,
            'employment_type': [if (q.employmentType != null) q.employmentType],
            'work_mode': [if (q.remoteOnly) 'remote'],
            'sort': q.sort,
            'page': q.page,
            'page_size': q.pageSize,
          },
        )
        as Map<String, dynamic>,
  );

  @override
  Future<JobDetail> detail(String id) async => JobDetail.fromJson(
    await _api.get('/api/v1/jobs/$id') as Map<String, dynamic>,
  );

  @override
  Future<Match> match(String id) async => Match.fromJson(
    await _api.get('/api/v1/jobs/$id/match') as Map<String, dynamic>,
  );

  @override
  Future<RecommendationPage> recommendations({int pageSize = 5}) async =>
      RecommendationPage.fromJson(
        await _api.get(
              '/api/v1/recommendations',
              query: {'page_size': pageSize},
            )
            as Map<String, dynamic>,
      );
}

final jobsRepositoryProvider = Provider<JobsRepository>(
  (ref) => ApiJobsRepository(ref.watch(apiClientProvider)),
);
