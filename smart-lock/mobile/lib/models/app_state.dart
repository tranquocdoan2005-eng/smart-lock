import 'dart:async';
import 'dart:math';
import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';
import '../api/api_client.dart';

DateTime? parseUtc(dynamic value) {
  if (value is! String || value.isEmpty) return null;
  final hasZone=RegExp(r'(Z|[+-]\d{2}:?\d{2})$',caseSensitive:false).hasMatch(value);
  return DateTime.tryParse(hasZone?value:'${value}Z')?.toUtc();
}

Map<String,dynamic> object(dynamic value) {
  if(value is! Map<String,dynamic>) throw const ApiException('Phản hồi API sai định dạng.',502);
  return value;
}

class DeviceStatus {
  final String deviceId,mode,connection,door,bolt,alarm;
  final int remaining,failedAttempts;
  final num? outside,inside;
  final DateTime? updatedAt;
  DeviceStatus(Map<String,dynamic> json):
    deviceId=json['device_id']?.toString()??'—',
    mode=['mock','hardware'].contains(json['mode'])?json['mode'] as String:'unknown',
    connection=['online','offline','stale'].contains(json['connection'])?json['connection'] as String:'offline',
    door=['closed','open'].contains(json['door'])?json['door'] as String:'unknown',
    bolt=['locked','unlocked'].contains(json['bolt_commanded'])?json['bolt_commanded'] as String:'unknown',
    alarm=json['alarm']?.toString()??'unknown',
    remaining=json['lockout_remaining_s'] is num?max(0,(json['lockout_remaining_s'] as num).toInt()):0,
    failedAttempts=json['failed_attempts'] is num?max(0,(json['failed_attempts'] as num).toInt()):0,
    outside=json['distance_outside_cm'] is num?json['distance_outside_cm'] as num:null,
    inside=json['distance_inside_cm'] is num?json['distance_inside_cm'] as num:null,
    updatedAt=parseUtc(json['updated_at']);
  bool get stale => connection=='stale'||updatedAt==null||
      DateTime.now().toUtc().difference(updatedAt!).inSeconds>8;
}

class LockEvent {
  final String id,code,source;
  final DateTime? time;
  LockEvent(Map<String,dynamic> j):id=j['id']?.toString()??'',code=j['event']?.toString()??'UNKNOWN',
    source=j['source']?.toString()??'UNKNOWN',time=parseUtc(j['timestamp']);
  bool get failed => ['AUTH_FAILED','LOCKOUT','DOOR_OPEN','INVALID_COMMAND','INVALID_PIN_FORMAT','FAILED','TIMED_OUT','TIMEOUT'].contains(code);
  bool get succeeded => ['UNLOCKED','LOCKED','PIN_CHANGED','AUTO_LOCK','AUTO_LOCKED'].contains(code);
  String get label => switch(code) {
    'UNLOCKED'=>'Đã ra lệnh mở chốt','LOCKED'=>'Đã ra lệnh khóa chốt',
    'PIN_CHANGED'=>'Đã đổi mã PIN','AUTH_FAILED'=>'Sai mã PIN','LOCKOUT'=>'Khóa tạm thời',
    'DOOR_OPEN'=>'Cửa đang mở','DOOR_CLOSED'=>'Cửa đã đóng','AUTO_LOCK'||'AUTO_LOCKED'=>'Tự động khóa',
    'SYSTEM_START'=>'Hệ thống khởi động','DOOR_OPEN_TOO_LONG'=>'Cửa mở quá lâu',
    'DOOR_OPEN_WHILE_LOCKED'=>'Cửa mở khi đã ra lệnh khóa','TIMED_OUT'||'TIMEOUT'=>'Hết thời gian chờ',
    _=>code,
  };
}
String uuidV4() {
  final random=Random.secure();
  final b=List<int>.generate(16,(_)=>random.nextInt(256));
  b[6]=(b[6]&15)|64; b[8]=(b[8]&63)|128;
  final h=b.map((v)=>v.toRadixString(16).padLeft(2,'0')).join();
  return '${h.substring(0,8)}-${h.substring(8,12)}-${h.substring(12,16)}-${h.substring(16,20)}-${h.substring(20)}';
}
class AppState extends ChangeNotifier {
  final ApiClient Function(String) _makeApi;
  AppState({ApiClient Function(String)? makeApi}):_makeApi=makeApi??((url)=>ApiClient(baseUrl:url));
  String username='',role='',server='http://127.0.0.1:8000/api/v1',sessionNotice='';
  DeviceStatus? device;
  bool backendOnline=false,active=true,loggingIn=false,busy=false,loadingEvents=false,eventsLoaded=false;
  bool _polling=false,_checking=false,_disposed=false,_loading=false;
  int _epoch=0,_statusGeneration=0;
  bool _registering=false;
  String? pendingId;
  String commandMessage='',eventsError='',statusError='';
  bool commandError=false;
  DateTime? _expires;
  String? nextCursor;
  List<LockEvent> events=[];
  ApiClient? _api;
  Timer? _timer;
  bool get loggedIn=>username.isNotEmpty;
  bool get controllable=>loggedIn&&active&&backendOnline&&device!=null&&device!.mode!='unknown'&&
      device!.connection=='online'&&!device!.stale&&!busy&&pendingId==null;
  bool get pinAllowed=>controllable&&device!.remaining==0;
  bool get lockAllowed=>controllable&&device!.door=='closed'&&device!.remaining==0;
  bool get ready=>!_loading;
  void _notify(){if(!_disposed)notifyListeners();}
  bool _current(int epoch)=>!_disposed&&epoch==_epoch;
  Future<void> init() async {
    _loading=true;
    try {
      final prefs=await SharedPreferences.getInstance();
      final saved=prefs.getString('smartlock_base_url');
      if(saved!=null) server=saved;
    } catch (_) {} finally {_loading=false;_notify();}
  }
  Future<void> setServer(String value) async {
    if(loggedIn||loggingIn) throw const ApiException('Đăng xuất trước khi đổi máy chủ.');
    final prefs=await SharedPreferences.getInstance();
    if(!await prefs.setString('smartlock_base_url',value)) throw const ApiException('Không lưu được cấu hình.');
    server=value;_notify();
  }
  void setActive(bool value){
    active=value;
    if(!value){_timer?.cancel();_timer=null;}
    else if(loggedIn){_startPolling();unawaited(refresh());}
    _notify();
  }
  Future<void> login(String name,String password) async {
    if(loggingIn||loggedIn)return;
    loggingIn=true;sessionNotice='';_notify();
    final epoch=++_epoch;
    final api=_makeApi(server);
    try{
      final json=object(await api.post('/auth/login',body:{'username':name,'password':password,'client':'MOBILE'}));
      final user=object(json['user']);
      final token=json['access_token'];
      if(token is! String||token.isEmpty||user['username'] is! String||
          !['admin','operator'].contains(user['role'])) throw const ApiException('Phản hồi đăng nhập không hợp lệ.',502);
      if(!_current(epoch)){api.close();return;}
      api.token=token;_api=api;username=user['username'];role=user['role'];
      final ttl=json['expires_in'];_expires=DateTime.now().add(Duration(seconds:ttl is int&&ttl>0?ttl:28800));
      backendOnline=true;statusError='';_startPolling();unawaited(refresh());unawaited(loadEvents(reset:true));
    } catch(e) {
      api.close();
      if(_current(epoch)) sessionNotice=e is ApiException?e.message:'Không thể đăng nhập.';
    } finally {if(_current(epoch)){loggingIn=false;_notify();}}
  }

  Future<bool> register(String name,String password,String confirmPassword) async {
    if(loggingIn||loggedIn||_registering)return false;
    loggingIn=true;_registering=true;sessionNotice='';_notify();
    final epoch=++_epoch;
    final api=_makeApi(server);
    try{
      final json=object(await api.post('/auth/register',body:{
        'username':name,'password':password,'confirm_password':confirmPassword,'client':'MOBILE'}));
      final user=object(json['user']);
      if(user['username'] is! String||
          !['admin','operator'].contains(user['role'])) throw const ApiException('Phản hồi đăng ký không hợp lệ.',502);
      if(!_current(epoch))return false;
      sessionNotice='Đăng ký thành công. Vui lòng đăng nhập.';
      return true;
    } catch(e) {
      if(_current(epoch)) sessionNotice=e is ApiException?e.message:'Không thể đăng ký.';
      return false;
    } finally {
      api.close();
      _registering=false;
      if(_current(epoch)){loggingIn=false;_notify();}
    }
  }
  void _startPolling(){
    _timer?.cancel();
    if(active&&loggedIn) _timer=Timer.periodic(const Duration(seconds:2),(_)=>unawaited(refresh()));
  }
  void _clearSession(String reason){
    ++_epoch;_timer?.cancel();_timer=null;_api?.close();_api=null;
    username='';role='';backendOnline=false;device=null;events=[];nextCursor=null;eventsLoaded=false;
    busy=false;pendingId=null;_checking=false;_polling=false;loggingIn=false;loadingEvents=false;_expires=null;
    commandMessage='';commandError=false;eventsError='';statusError='';sessionNotice=reason;_notify();
  }
  void _handle(ApiException e){
    if(e.status==401){_clearSession('Phiên đã hết hạn. Vui lòng đăng nhập lại.');return;}
    if(e.network){backendOnline=false;statusError=e.message;}
    _notify();
  }
  Future<void> logout()async{
    if(!loggedIn||busy)return;
    final api=_api;final epoch=_epoch;
    busy=true;_notify();
    try {await api?.post('/auth/logout');}
    catch(_){/* Always clear the local session, even if logout cannot reach server. */}
    finally{if(_current(epoch))_clearSession('Đã đăng xuất.');}
  }
  Future<void> refresh()async{
    if(!loggedIn||!active||_polling)return;
    if(_expires?.isBefore(DateTime.now())??false){_clearSession('Phiên đã hết hạn. Vui lòng đăng nhập lại.');return;}
    final epoch=_epoch;final api=_api!;final generation=_statusGeneration;_polling=true;
    try{
      final json=object(await api.get('/device/status'));
      if(!_current(epoch)||generation!=_statusGeneration)return;
      device=DeviceStatus(json);backendOnline=true;statusError='';_notify();
      if(pendingId!=null&&!busy) await checkPending();
    } on ApiException catch(e){if(_current(epoch)){statusError=e.message;backendOnline=false;_handle(e);}}
      catch(_){if(_current(epoch)){backendOnline=false;statusError='Dữ liệu trạng thái không hợp lệ.';_notify();}}
      finally{if(_current(epoch))_polling=false;}
  }
  Future<void> loadEvents({bool reset=false})async{
    if(!loggedIn||loadingEvents||(!reset&&eventsLoaded&&nextCursor==null))return;
    final epoch=_epoch;final api=_api!;loadingEvents=true;eventsError='';_notify();
    try{
      final cursor=reset?null:nextCursor;
      final path='/events?limit=50${cursor==null?'':'&before_id=${Uri.encodeQueryComponent(cursor)}'}';
      final json=object(await api.get(path));if(!_current(epoch))return;
      final raw=json['items'];if(raw is! List)throw const ApiException('Lịch sử không đúng định dạng.',502);
      final items=raw.map((e)=>LockEvent(object(e))).toList();
      final all=<String,LockEvent>{if(!reset)for(final e in events)e.id:e,for(final e in items)e.id:e};
      events=all.values.toList();nextCursor=json['next_cursor'] is String?json['next_cursor'] as String:null;
      if(cursor!=null&&cursor==nextCursor)nextCursor=null;
      eventsLoaded=true;
    } on ApiException catch(e){if(_current(epoch)){eventsError=e.message;_handle(e);}}
      catch(_){if(_current(epoch))eventsError='Không đọc được lịch sử.';}
      finally{if(_current(epoch)){loadingEvents=false;_notify();}}
  }
  bool validPin(String p)=>RegExp(r'^\d{4,8}$').hasMatch(p);
  Future<bool> unlock(String pin)async {
    if(!validPin(pin)||!pinAllowed)return false;
    return _command('unlock',{'pin':pin});
  }
  Future<bool> lock()async{
    if(!lockAllowed)return false;
    return _command('lock',{});
  }
  Future<bool> changePin(String old,String next)async{
    if(!validPin(old)||!validPin(next)||!pinAllowed)return false;
    return _command('change-pin',{'old_pin':old,'new_pin':next});
  }
  Future<bool> _command(String route,Map<String,dynamic> payload)async{
    if(!controllable)return false;
    final id=uuidV4(),epoch=_epoch,api=_api!;
    bool acknowledged=false;
    busy=true;pendingId=id;commandMessage='Đang chờ xác nhận từ thiết bị…';commandError=false;_notify();
    try{
      // Exactly one POST. Never retry an actuator command.
      final raw=await api.post('/device/$route',body:{'request_id':id,...payload});
      acknowledged=true;
      payload.clear();
      if(!_current(epoch))return false;
      // Current FastAPI snapshot incorrectly serializes (object,202) as an array.
      // Accept only the exact known wrapper while still requiring matching request ID.
      final body=object(raw is List&&raw.length==2&&raw[1]==202?raw[0]:raw);
      if(body['request_id']!=id)throw const ApiException('Mã lệnh phản hồi không khớp.',502);
      final deadline=DateTime.now().add(const Duration(seconds:12));
      while(_current(epoch)&&active&&DateTime.now().isBefore(deadline)){
        final result=object(await api.get('/commands/$id'));
        if(!_current(epoch))return false;
        final terminal=_applyResult(id,result);
        if(terminal!=null)return terminal;
        await Future<void>.delayed(const Duration(milliseconds:750));
      }
      if(_current(epoch)){commandError=true;commandMessage='Chưa xác nhận kết quả. Không gửi lại lệnh.';}
      return false;
    } on ApiException catch(e){
      if(_current(epoch)){
        // Only definite immediate rejection clears the ID; timeouts and server errors are ambiguous.
        if(!acknowledged&&[403,409,422,429,503].contains(e.status)){pendingId=null;commandMessage=e.message;}
        else{commandMessage='Chưa xác nhận kết quả: ${e.message}';}
        commandError=true;_handle(e);
      }
      return false;
    } catch(_){
      if(_current(epoch)){commandError=true;commandMessage='Chưa xác nhận kết quả. Không gửi lại lệnh.';}
      return false;
    } finally {
      payload.clear();
      if(_current(epoch)){busy=false;_notify();unawaited(refresh());unawaited(loadEvents(reset:true));}
    }
  }
  bool? _applyResult(String id,Map<String,dynamic> result){
    if(result['request_id']!=id)throw const ApiException('Mã lệnh phản hồi không khớp.',502);
    final status=result['status'];
    if(status=='pending')return null;
    if(!['succeeded','failed','timed_out'].contains(status))throw const ApiException('Trạng thái lệnh không hợp lệ.',502);
    pendingId=null;_statusGeneration++;device=null;commandError=status!='succeeded';
    commandMessage=switch(result['code']){
      'UNLOCKED' when !commandError=>'Đã ra lệnh mở chốt.',
      'LOCKED' when !commandError=>'Đã ra lệnh khóa chốt.',
      'PIN_CHANGED' when !commandError=>'Đã đổi mã PIN.',
      'AUTH_FAILED'=>'Mã PIN không chính xác.',
      'LOCKOUT'=>'Thiết bị đang khóa tạm thời.',
      'DOOR_OPEN'=>'Cửa đang mở, không thể khóa.',
      'INVALID_PIN_FORMAT'=>'Định dạng PIN không hợp lệ.',
      _=>status=='timed_out'?'Máy chủ báo hết thời gian chờ, hãy kiểm tra trạng thái.':commandError?'Thiết bị từ chối lệnh.':'Lệnh đã được xác nhận.',
    };
    _notify();return !commandError;
  }
  Future<void> checkPending()async{
    if(!loggedIn||pendingId==null||busy||_checking||!active)return;
    final id=pendingId!,epoch=_epoch,api=_api!;_checking=true;
    try{
      final result=object(await api.get('/commands/$id'));
      if(_current(epoch)){
        final done=_applyResult(id,result);
        if(done!=null){unawaited(loadEvents(reset:true));}
        else{commandMessage='Lệnh chưa có phản hồi cuối. Không gửi lại lệnh.';_notify();}
      }
    }on ApiException catch(e){if(_current(epoch)){commandError=true;commandMessage='Chưa xác nhận: ${e.message}';_handle(e);}}
     catch(_){if(_current(epoch)){commandError=true;commandMessage='Chưa đọc được kết quả lệnh.';_notify();}}
     finally{if(_current(epoch))_checking=false;}
  }
  @override
  void dispose(){_disposed=true;_epoch++;_timer?.cancel();_api?.close();super.dispose();}
}
