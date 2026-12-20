import 'package:flutter/material.dart';
import 'screens/login.dart';

void main() {
  runApp(const SmartLockApp());
}

class SmartLockApp extends StatelessWidget {
  const SmartLockApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'Nhat Lock',
      theme: ThemeData(primaryColor: const Color(0xFF2563EB)),
      home: const LoginScreen(),
    );
  }
}