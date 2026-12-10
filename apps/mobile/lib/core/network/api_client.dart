import 'package:dio/dio.dart';

/// Safe, user-facing API failure. Never carries stack traces or server internals.
class ApiException implements Exception {
  ApiException(
    this.status,
    this.code,
    this.message, {
    this.requestId,
    this.retryAfter,
  });
  final int status;
  final String code;
  final String message;
  final String? requestId;
  final int? retryAfter;

  @override
  String toString() => 'ApiException($status, $code, $message)';
}

typedef IdentityReader = String? Function();

/// The only place that knows the base URL, auth header and error mapping. Features use repositories on top.
class ApiClient {
  ApiClient({
    required String baseUrl,
    required IdentityReader identity,
    Dio? dio,
  }) : dio =
           dio ??
           Dio(
             BaseOptions(
               baseUrl: baseUrl,
               connectTimeout: const Duration(seconds: 10),
               receiveTimeout: const Duration(
                 seconds: 100,
               ), // the agent can take a while
               listFormat: ListFormat.multi,
               validateStatus: (_) => true, // we map errors ourselves
               headers: {'Accept': 'application/json'},
             ),
           ) {
    this.dio.options.baseUrl = baseUrl;
    this.dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) {
          final id = identity();
          if (id != null && id.isNotEmpty) options.headers['X-Demo-User'] = id;
          handler.next(options);
        },
      ),
    );
  }

  final Dio dio;

  Future<dynamic> get(String path, {Map<String, dynamic>? query}) =>
      _send('GET', path, query: query);
  Future<dynamic> post(
    String path, {
    Object? body,
    Map<String, dynamic>? query,
  }) => _send('POST', path, body: body, query: query);
  Future<dynamic> put(String path, {Object? body}) =>
      _send('PUT', path, body: body);
  Future<dynamic> patch(String path, {Object? body}) =>
      _send('PATCH', path, body: body);
  Future<dynamic> delete(String path) => _send('DELETE', path);

  Future<dynamic> _send(
    String method,
    String path, {
    Object? body,
    Map<String, dynamic>? query,
  }) async {
    final Response<dynamic> res;
    try {
      res = await dio.request<dynamic>(
        path,
        data: body,
        queryParameters: _clean(query),
        options: Options(method: method, responseType: ResponseType.json),
      );
    } on DioException catch (e) {
      throw _map(e);
    }
    final status = res.statusCode ?? 0;
    if (status >= 200 && status < 300) {
      return status == 204 || res.data == '' ? null : res.data;
    }
    throw _fromResponse(res);
  }

  static Map<String, dynamic>? _clean(Map<String, dynamic>? q) {
    if (q == null) return null;
    final out = <String, dynamic>{};
    q.forEach((k, v) {
      if (v == null || v == '' || (v is List && v.isEmpty)) return;
      out[k] = v;
    });
    return out;
  }

  ApiException _map(DioException e) {
    switch (e.type) {
      case DioExceptionType.connectionTimeout:
      case DioExceptionType.sendTimeout:
      case DioExceptionType.receiveTimeout:
        return ApiException(
          0,
          'timeout',
          'The server took too long to respond. Please try again.',
        );
      case DioExceptionType.badResponse:
        return e.response != null
            ? _fromResponse(e.response!)
            : ApiException(0, 'http_error', 'Request failed');
      default:
        return ApiException(
          0,
          'network_error',
          'Could not reach the server. Check your connection and try again.',
        );
    }
  }

  ApiException _fromResponse(Response<dynamic> res) {
    final data = res.data;
    String code = 'http_error';
    String message = 'Request failed (${res.statusCode})';
    String? requestId;
    if (data is Map && data['error'] is Map) {
      final err = data['error'] as Map;
      code = (err['code'] as String?) ?? code;
      message = (err['message'] as String?) ?? message;
      requestId = err['request_id'] as String?;
    }
    final retry = int.tryParse(res.headers.value('retry-after') ?? '');
    return ApiException(
      res.statusCode ?? 0,
      code,
      message,
      requestId: requestId,
      retryAfter: retry,
    );
  }
}
