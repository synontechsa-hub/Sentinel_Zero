import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:sentinel_zero/models/signal_model.dart';
import 'package:sentinel_zero/providers/signal_provider.dart';

class DashboardPage extends ConsumerWidget {
  const DashboardPage({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final statsAsync = ref.watch(statsProvider);
    final signalsAsync = ref.watch(signalsProvider('demo_user_123'));

    return Scaffold(
      appBar: AppBar(
        title: const Text('SENTINEL ZERO', style: TextStyle(fontWeight: FontWeight.bold, letterSpacing: 2)),
        actions: [
          IconButton(
            icon: const Icon(Icons.refresh),
            onPressed: () {
              ref.invalidate(statsProvider);
              ref.invalidate(signalsProvider('demo_user_123'));
            },
          ),
          IconButton(icon: const Icon(Icons.notifications_active), onPressed: () {}),
        ],
      ),
      body: Padding(
        padding: const EdgeInsets.all(16.0),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            statsAsync.when(
              data: (stats) => _MarketSummary(stats: stats),
              loading: () => const _MarketSummarySkeleton(),
              error: (err, stack) => const _ErrorState(message: 'Failed to load stats'),
            ),
            const SizedBox(height: 24),
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text('LIVE SIGNALS', style: Theme.of(context).textTheme.titleMedium?.copyWith(color: Colors.white54)),
                const Icon(Icons.filter_list, size: 20, color: Colors.white54),
              ],
            ),
            const SizedBox(height: 12),
            Expanded(
              child: signalsAsync.when(
                data: (signals) => _SignalList(signals: signals),
                loading: () => const Center(child: CircularProgressIndicator()),
                error: (err, stack) => const _ErrorState(message: 'Failed to fetch signals'),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _MarketSummary extends StatelessWidget {
  final MarketStats stats;
  const _MarketSummary({required this.stats});

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Theme.of(context).colorScheme.surface,
        borderRadius: BorderRadius.circular(12),
      ),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceAround,
        children: [
          _StatItem(label: 'ACTIVE SIGNALS', value: stats.activeSignals.toString()),
          _StatItem(label: 'WIN RATE', value: stats.winRate, color: const Color(0xFF00E676)),
          _StatItem(label: 'TOTAL PNL', value: stats.totalPnl, color: const Color(0xFF00E676)),
        ],
      ),
    );
  }
}

class _MarketSummarySkeleton extends StatelessWidget {
  const _MarketSummarySkeleton();

  @override
  Widget build(BuildContext context) {
    return Container(
      height: 80,
      decoration: BoxDecoration(
        color: Theme.of(context).colorScheme.surface.withOpacity(0.5),
        borderRadius: BorderRadius.circular(12),
      ),
      child: const Center(child: Text('Loading...', style: TextStyle(fontSize: 10, color: Colors.white24))),
    );
  }
}

class _ErrorState extends StatelessWidget {
  final String message;
  const _ErrorState({required this.message});

  @override
  Widget build(BuildContext context) {
    return Center(
      child: Text(message, style: const TextStyle(color: Colors.redAccent, fontSize: 12)),
    );
  }
}

class _StatItem extends StatelessWidget {
  final String label;
  final String value;
  final Color? color;

  const _StatItem({required this.label, required this.value, this.color});

  @override
  Widget build(BuildContext context) {
    return Column(
      children: [
        Text(label, style: const TextStyle(fontSize: 10, color: Colors.white38)),
        const SizedBox(height: 4),
        Text(value, style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold, color: color)),
      ],
    );
  }
}

class _SignalList extends StatelessWidget {
  final List<SignalModel> signals;
  const _SignalList({required this.signals});

  @override
  Widget build(BuildContext context) {
    if (signals.isEmpty) {
      return const Center(child: Text('No active signals found', style: TextStyle(color: Colors.white24)));
    }
    return ListView.separated(
      itemCount: signals.length,
      separatorBuilder: (_, __) => const SizedBox(height: 12),
      itemBuilder: (context, index) => _SignalCard(signal: signals[index]),
    );
  }
}

class _SignalCard extends StatelessWidget {
  final SignalModel signal;
  const _SignalCard({required this.signal});

  @override
  Widget build(BuildContext context) {
    final isLong = signal.signalType.toLowerCase() == 'long';
    final signalColor = isLong ? const Color(0xFF00E676) : Colors.redAccent;

    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: Theme.of(context).colorScheme.surface.withOpacity(0.5),
        borderRadius: BorderRadius.circular(12),
        border: Border.all(color: Colors.white10),
      ),
      child: Column(
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(signal.pairName, style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 16)),
                  Text(
                    '${signal.signalType.toUpperCase()} Signal',
                    style: TextStyle(color: signalColor, fontSize: 12),
                  ),
                ],
              ),
              Text(
                '${(signal.confidenceScore * 100).toInt()}% Confidence',
                style: const TextStyle(color: Colors.white54, fontSize: 12),
              ),
            ],
          ),
          const Divider(height: 24, color: Colors.white10),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              _SignalDetail(label: 'ENTRY', value: signal.entryPrice.toStringAsFixed(2)),
              _SignalDetail(label: 'TARGET', value: signal.targetPrice.toStringAsFixed(2)),
              _SignalDetail(label: 'STOP', value: signal.stopLoss.toStringAsFixed(2)),
            ],
          ),
        ],
      ),
    );
  }
}

class _SignalDetail extends StatelessWidget {
  final String label;
  final String value;

  const _SignalDetail({required this.label, required this.value});

  @override
  Widget build(BuildContext context) {
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(label, style: const TextStyle(fontSize: 10, color: Colors.white38)),
        Text(value, style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 14)),
      ],
    );
  }
}
