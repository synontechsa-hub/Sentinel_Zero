class SignalModel {
  final String id;
  final String pairName;
  final String signalType;
  final double entryPrice;
  final double targetPrice;
  final double stopLoss;
  final double confidenceScore;
  final String reasoning;
  final String status;
  final DateTime createdAt;

  SignalModel({
    required this.id,
    required this.pairName,
    required this.signalType,
    required this.entryPrice,
    required this.targetPrice,
    required this.stopLoss,
    required this.confidenceScore,
    required this.reasoning,
    required this.status,
    required this.createdAt,
  });

  factory SignalModel.fromJson(Map<String, dynamic> json) {
    return SignalModel(
      id: json['id'],
      pairName: json['pair_name'],
      signalType: json['signal_type'],
      entryPrice: (json['entry_price'] as num).toDouble(),
      targetPrice: (json['target_price'] as num).toDouble(),
      stopLoss: (json['stop_loss'] as num).toDouble(),
      confidenceScore: (json['confidence_score'] as num).toDouble(),
      reasoning: json['reasoning'] ?? '',
      status: json['status'],
      createdAt: DateTime.parse(json['created_at']),
    );
  }
}

class MarketStats {
  final int activeSignals;
  final String winRate;
  final String totalPnl;

  MarketStats({
    required this.activeSignals,
    required this.winRate,
    required this.totalPnl,
  });

  factory MarketStats.fromJson(Map<String, dynamic> json) {
    return MarketStats(
      activeSignals: json['active_signals'],
      winRate: json['win_rate'],
      totalPnl: json['total_pnl'],
    );
  }
}
