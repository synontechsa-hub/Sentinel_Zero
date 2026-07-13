import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:sentinel_zero/pages/dashboard_page.dart';

void main() {
  runApp(
    const ProviderScope(
      child: SentinelZeroApp(),
    ),
  );
}

class SentinelZeroApp extends StatelessWidget {
  const SentinelZeroApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Sentinel Zero',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        brightness: Brightness.dark,
        primaryColor: const Color(0xFF00E676), // Neon Green for "Live" feel
        scaffoldBackgroundColor: const Color(0xFF0A0E12),
        textTheme: GoogleFonts.interTextTheme(ThemeData.dark().textTheme),
        colorScheme: const ColorScheme.dark(
          primary: Color(0xFF00E676),
          secondary: Color(0xFF2979FF),
          surface: Color(0xFF1E2329),
        ),
      ),
      home: const DashboardPage(),
    );
  }
}
