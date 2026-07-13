import 'package:dio/dio.dart';
import 'package:sentinel_zero/models/signal_model.dart';

class ApiService {
  late final Dio _dio;

  ApiService() {
    _dio = Dio(BaseOptions(
      baseUrl: 'http://localhost:8000',
      connectTimeout: const Duration(seconds: 5),
      receiveTimeout: const Duration(seconds: 3),
    ));

    // JWT Interceptor for secure sessions
    _dio.interceptors.add(InterceptorsWrapper(
      onRequest: (options, handler) async {
        // In a real app, retrieve from secure storage (e.g., flutter_secure_storage)
        const String? token = 'MOCK_JWT_TOKEN_FOR_AUDIT'; 
        if (token != null) {
          options.headers['Authorization'] = 'Bearer $token';
        }
        return handler.next(options);
      },
      onError: (DioException e, handler) {
        if (e.response?.statusCode == 401) {
          // Handle token expiration / unauthorized
        }
        return handler.next(e);
      },
    ));
  }

  Future<List<SignalModel>> getSignals(String userId) async {
    try {
      final response = await _dio.get('/api/v1/signals', queryParameters: {'user_id': userId});
      return (response.data as List).map((s) => SignalModel.fromJson(s)).toList();
    } catch (e) {
      rethrow;
    }
  }

  Future<MarketStats> getStats() async {
    try {
      final response = await _dio.get('/api/v1/stats');
      return MarketStats.fromJson(response.data);
    } catch (e) {
      rethrow;
    }
  }
}
