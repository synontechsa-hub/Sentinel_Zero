import 'package:dio/dio.dart';
import 'package:sentinel_zero/models/signal_model.dart';

class ApiService {
  final Dio _dio = Dio(BaseOptions(
    baseUrl: 'http://localhost:8000', // Update for physical device testing
    connectTimeout: const Duration(seconds: 5),
    receiveTimeout: const Duration(seconds: 3),
  ));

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
