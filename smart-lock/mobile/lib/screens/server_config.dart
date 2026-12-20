import 'package:flutter/material.dart';

class ServerConfigScreen extends StatelessWidget {
  const ServerConfigScreen({super.key});

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Cau hinh may chu')),
      body: const Padding(
        padding: EdgeInsets.all(24),
        child: Text('Nhap API base URL, vi du http://192.168.1.10:8000/api/v1'),
      ),
    );
  }
}