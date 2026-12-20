import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:smart_lock_mobile/api/api_client.dart';
import 'package:smart_lock_mobile/models/app_state.dart';

void main() {
  test('request uses correct URL and bearer token; login client is MOBILE', () async {
    final api=ApiClient(baseUrl:'http://localhost:8000/api/v1',client:MockClient((request)async{
      expect(request.url.path,'/api/v1/auth/login');
      expect(request.headers['Authorization'],'Bearer test-token');
      expect(jsonDecode(request.body)['client'],'MOBILE');
      return http.Response('{"ok":true}',200);
    }));
    api.token='test-token';
    expect(await api.post('/auth/login',body:{'client':'MOBILE'}),{'ok':true});
    api.close();
  });
  test('HTTP 401 is an explicit error', () async {
    final api=ApiClient(baseUrl:'http://localhost:8000/api/v1',client:MockClient((_)async=>http.Response('{}',401)));
    await expectLater(api.get('/device/status'),throwsA(isA<ApiException>().having((e)=>e.status,'status',401)));
    api.close();
  });
  test('UUID has version 4 and correct format',(){
    final a=uuidV4(),b=uuidV4();
    expect(a,isNot(b));
    expect(a, matches(RegExp(r'^[a-f0-9]{8}-[a-f0-9]{4}-4[a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$')));
  });
  test('old telemetry and missing timestamps are stale',(){
    expect(DeviceStatus({'connection':'online','updated_at':'2020-01-01T00:00:00Z'}).stale,isTrue);
    expect(DeviceStatus({'connection':'online'}).stale,isTrue);
    expect(parseUtc('2026-12-15T08:30:00')?.isUtc,isTrue);
  });
}
