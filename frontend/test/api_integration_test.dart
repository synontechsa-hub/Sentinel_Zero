import 'package:flutter_test/flutter_test.dart';
import 'package:sentinel_zero/models/signal_model.dart';

void main() {
  group('SignalModel Serialization Tests', () {
    test('SignalModel.fromJson creates valid object from map', () {
      final json = {
        'id': 'test-uuid-123',
        'pair_name': 'BTC/USDT',
        'signal_type': 'long',
        'entry_price': 65000.0,
        'target_price': 67000.0,
        'stop_loss': 64000.0,
        'confidence_score': 0.85,
        'reasoning': 'Strong support at 64k',
        'status': 'active',
        'created_at': '2026-07-13T10:00:00Z',
      };

      final signal = SignalModel.fromJson(json);

      expect(signal.id, 'test-uuid-123');
      expect(signal.pairName, 'BTC/USDT');
      expect(signal.signalType, 'long');
      expect(signal.entryPrice, 65000.0);
      expect(signal.confidenceScore, 0.85);
      expect(signal.status, 'active');
    });

    test('MarketStats.fromJson creates valid object from map', () {
      final json = {
        'active_signals': 5,
        'win_rate': '75%',
        'total_pnl': '+12.5%',
      };

      final stats = MarketStats.fromJson(json);

      expect(stats.activeSignals, 5);
      expect(stats.winRate, '75%');
      expect(stats.totalPnl, '+12.5%');
    });
  });
}
