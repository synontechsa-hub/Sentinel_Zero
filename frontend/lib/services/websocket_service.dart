import 'dart:convert';
import 'package:web_socket_channel/web_socket_channel.dart';
import 'package:sentinel_zero/providers/signal_provider.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';

class WebSocketService {
  final Ref _ref;
  WebSocketChannel? _channel;

  WebSocketService(this._ref);

  void connect() {
    const wsUrl = 'ws://localhost:8000/ws/signals';
    _channel = WebSocketChannel.connect(Uri.parse(wsUrl));

    _channel?.stream.listen((message) {
      final data = jsonDecode(message);
      _handleEvent(data);
    }, onDone: () {
      // Attempt reconnect after delay
      Future.delayed(const Duration(seconds: 5), () => connect());
    });
  }

  void _handleEvent(Map<String, dynamic> event) {
    final type = event['type'];
    final data = event['data'];

    // Instantly invalidate providers to trigger UI refresh
    if (type == 'new_signal' || type == 'signal_closed') {
      _ref.invalidate(signalsProvider);
      _ref.invalidate(statsProvider);
    }
  }

  void dispose() {
    _channel?.sink.close();
  }
}

final websocketServiceProvider = Provider((ref) {
  final service = WebSocketService(ref);
  service.connect();
  ref.onDispose(() => service.dispose());
  return service;
});
