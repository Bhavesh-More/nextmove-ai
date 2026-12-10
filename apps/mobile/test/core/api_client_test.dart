import 'dart:convert';
import 'dart:typed_data';

import 'package:dio/dio.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:nextmove_mobile/core/network/api_client.dart';

class FakeAdapter implements HttpClientAdapter {
  FakeAdapter(this.handler);
  final ResponseBody Function(RequestOptions) handler;
  final List<RequestOptions> requests = [];

  @override
  Future<ResponseBody> fetch(
    RequestOptions options,
    Stream<Uint8List>? requestStream,
    Future<void>? cancelFuture,
  ) async {
    requests.add(options);
    return handler(options);
  }

  @override
  void close({bool force = false}) {}
}

ResponseBody json200(
  Object body, {
  int status = 200,
  Map<String, List<String>>? headers,
}) => ResponseBody.fromString(
  jsonEncode(body),
  status,
  headers: {
    Headers.contentTypeHeader: ['application/json'],
    ...?headers,
  },
);

ApiClient client(FakeAdapter adapter, {String? identity = 'me@example.com'}) {
  final api = ApiClient(baseUrl: 'http://api.test', identity: () => identity);
  api.dio.httpClientAdapter = adapter;
  return api;
}

void main() {
  test('sends the demo identity header and parses JSON', () async {
    final a = FakeAdapter((_) => json200({'headline': 'x'}));
    final data = await client(a).get('/api/v1/profile');
    expect(data['headline'], 'x');
    expect(a.requests.single.headers['X-Demo-User'], 'me@example.com');
    expect(a.requests.single.uri.toString(), 'http://api.test/api/v1/profile');
  });

  test('omits the identity header when signed out', () async {
    final a = FakeAdapter((_) => json200({}));
    await client(a, identity: null).get('/x');
    expect(a.requests.single.headers.containsKey('X-Demo-User'), isFalse);
  });

  test('repeats array query params and drops empty values', () async {
    final a = FakeAdapter((_) => json200({'items': []}));
    await client(a).get(
      '/api/v1/jobs',
      query: {
        'q': 'react',
        'employment_type': ['full_time', 'contract'],
        'location': '',
        'page': 2,
        'nothing': null,
      },
    );
    final uri = a.requests.single.uri;
    expect(uri.queryParametersAll['employment_type'], [
      'full_time',
      'contract',
    ]);
    expect(uri.queryParameters['q'], 'react');
    expect(uri.queryParameters['page'], '2');
    expect(uri.queryParameters.containsKey('location'), isFalse);
    expect(uri.queryParameters.containsKey('nothing'), isFalse);
  });

  test('maps the backend error envelope to ApiException', () async {
    final a = FakeAdapter(
      (_) => json200({
        'error': {
          'code': 'not_found',
          'message': 'Job not found',
          'request_id': 'r1',
        },
      }, status: 404),
    );
    expect(
      () => client(a).get('/api/v1/jobs/x'),
      throwsA(
        isA<ApiException>()
            .having((e) => e.status, 'status', 404)
            .having((e) => e.code, 'code', 'not_found')
            .having((e) => e.message, 'message', 'Job not found')
            .having((e) => e.requestId, 'requestId', 'r1'),
      ),
    );
  });

  test('network failures become a friendly ApiException', () async {
    final api = ApiClient(baseUrl: 'http://api.test', identity: () => null);
    api.dio.httpClientAdapter = FakeAdapter(
      (o) => throw DioException(
        requestOptions: o,
        type: DioExceptionType.connectionError,
      ),
    );
    expect(
      () => api.get('/x'),
      throwsA(
        isA<ApiException>()
            .having((e) => e.code, 'code', 'network_error')
            .having((e) => e.message, 'message', contains('reach the server')),
      ),
    );
  });

  test('timeouts are reported distinctly', () async {
    final api = ApiClient(baseUrl: 'http://api.test', identity: () => null);
    api.dio.httpClientAdapter = FakeAdapter(
      (o) => throw DioException(
        requestOptions: o,
        type: DioExceptionType.receiveTimeout,
      ),
    );
    expect(
      () => api.get('/x'),
      throwsA(isA<ApiException>().having((e) => e.code, 'code', 'timeout')),
    );
  });

  test('non-JSON error bodies and 204 are handled', () async {
    final a = FakeAdapter(
      (o) => o.method == 'DELETE'
          ? ResponseBody.fromString('', 204)
          : ResponseBody.fromString('<html>bad gateway</html>', 502),
    );
    final api = client(a);
    expect(
      () => api.get('/x'),
      throwsA(
        isA<ApiException>()
            .having((e) => e.code, 'code', 'http_error')
            .having((e) => e.status, 'status', 502),
      ),
    );
    expect(await api.delete('/y'), isNull);
  });

  test('retry-after is exposed on rate limits', () async {
    final a = FakeAdapter(
      (_) => json200(
        {
          'error': {'code': 'llm_rate_limited', 'message': 'slow down'},
        },
        status: 429,
        headers: {
          'retry-after': ['7'],
        },
      ),
    );
    expect(
      () => client(a).post('/x', body: {}),
      throwsA(isA<ApiException>().having((e) => e.retryAfter, 'retryAfter', 7)),
    );
  });
}
