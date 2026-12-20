import 'dart:convert';
import 'package:http/http.dart' as http;

class ApiClient {
  final String baseUrl;
  final http.Client client;
  String? _token;

  ApiClient({required this.baseUrl, http.Client? client})
      : client = client ?? http.Client();

  set token(String? value) => _token = value;

  Map<String, String> _headers({bool json = true}) {
    final headers = <String, String>{};
    if (_token != null) headers['Authorization'] = 'Bearer $_token';
    if (json) headers['Content-Type'] = 'application/json';
    return headers;
  }

  Future<http.Response> post(String path, {dynamic body}) async {
    return client.post(
      Uri.parse('$baseUrl$path'),
      headers: _headers(),
      body: body != null ? jsonEncode(body) : null,
    );
  }

  Future<http.Response> get(String path) async {
    return client.get(Uri.parse('$baseUrl$path'), headers: _headers());
  }
}