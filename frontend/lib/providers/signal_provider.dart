import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:sentinel_zero/models/signal_model.dart';
import 'package:sentinel_zero/services/api_service.dart';

final apiServiceProvider = Provider((ref) => ApiService());

final signalsProvider = FutureProvider.family<List<SignalModel>, String>((ref, userId) async {
  final apiService = ref.watch(apiServiceProvider);
  return apiService.getSignals(userId);
});

final statsProvider = FutureProvider<MarketStats>((ref) async {
  final apiService = ref.watch(apiServiceProvider);
  return apiService.getStats();
});
