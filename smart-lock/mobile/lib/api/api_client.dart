import 'dart:async';
import 'dart:convert';
import 'package:http/http.dart' as http;

class ApiException implements Exception {
  final int? status;
  final String message;
  const ApiException(this.message, [this.status]);
  bool get network => status == null;
  @override
  String toString() => message;
}

class ApiClient {
  final String baseUrl;
  final http.Client client;
  String? _token;

  ApiClient({required this.baseUrl, http.Client? client})
      : client = client ?? http.Client();

  set token(String? value) => _token = value;
  Map<String, String> _headers() => {
    'Accept': 'application/json',
    if (_token != null) 'Authorization': 'Bearer $_token',
  };

  Future<dynamic> request(String method, String path, {Map<String, dynamic>? body}) async {
    try {
      final uri = Uri.parse('$baseUrl$path');
      final response = await (method == 'GET'
          ? client.get(uri, headers: _headers())
          : client.post(uri, headers: {..._headers(), 'Content-Type': 'application/json'},
              body: body == null ? null : jsonEncode(body))).timeout(const Duration(seconds: 5));
      if (response.statusCode < 200 || response.statusCode >= 300) {
        throw ApiException(_error(response.statusCode), response.statusCode);
      }
      if (response.body.isEmpty) return null;
      // Do not log response/request bodies; they may contain credentials.
      try {
        return jsonDecode(utf8.decode(response.bodyBytes));
      } on FormatException {
        throw const ApiException('Máy chủ trả dữ liệu không hợp lệ.', 502);
      }
    } on TimeoutException {
      throw const ApiException('Hết thời gian chờ máy chủ.');
    } on http.ClientException {
      throw const ApiException('Không kết nối được máy chủ. Kiểm tra mạng, địa chỉ hoặc CORS.');
    }
  }

  Future<dynamic> get(String path) => request('GET', path);
  Future<dynamic> post(String path, {Map<String,dynamic>? body}) => request('POST', path, body:body);
  void close() { _token=null; client.close(); }
  static String _error(int code) => switch(code) {
    401 => 'Tài khoản không hợp lệ hoặc phiên đã hết hạn.',
    403 => 'Bạn không có quyền thực hiện thao tác.',
    404 => 'Không tìm thấy API hoặc yêu cầu.',
    409 => 'Thiết bị đang bận hoặc cửa đang mở.',
    422 => 'Dữ liệu không hợp lệ.',
    429 => 'Bạn đã gửi quá nhiều yêu cầu, vui lòng chờ một lúc.',
    503 => 'Máy chủ chưa kết nối Arduino.',
    _ => 'Máy chủ trả lỗi HTTP $code.',
  };
}
