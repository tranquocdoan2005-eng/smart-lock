import 'package:flutter/material.dart';
import '../api/api_client.dart';
import '../models/app_state.dart';
import '../widgets/ui.dart';
class ServerConfigScreen extends StatefulWidget {
 final AppState app;
 const ServerConfigScreen({super.key,required this.app});
 @override State<ServerConfigScreen> createState()=>_ServerConfigScreenState();
}
class _ServerConfigScreenState extends State<ServerConfigScreen>{
 late final TextEditingController url;
 String message='';bool working=false,ok=false;
 @override void initState(){super.initState();url=TextEditingController(text:widget.app.server);}
 @override void dispose(){url.dispose();super.dispose();}
 String? value(){
   final text=url.text.trim().replaceFirst(RegExp(r'/+$'),'');
   final u=Uri.tryParse(text);
   if(u==null||!['http','https'].contains(u.scheme)||u.host.isEmpty||u.userInfo.isNotEmpty||u.hasQuery||u.hasFragment||u.path!='/api/v1')return null;
   return text;
 }
 Future<void> run(bool save)async{
   final v=value();if(v==null){setState((){message='URL phải dùng HTTP/HTTPS và kết thúc bằng /api/v1.';ok=false;});return;}
   setState((){working=true;message='';});
   ApiClient? api;
   try{
     if(save){await widget.app.setServer(v);if(mounted)Navigator.pop(context,true);return;}
     api=ApiClient(baseUrl:v);
     final data=object(await api.get('/health'));
     if(data['status']!='ok')throw const ApiException('Máy chủ chưa sẵn sàng.',503);
     if(mounted)setState((){message='Backend phản hồi thành công.';ok=true;});
   }catch(e){if(mounted)setState((){ok=false;message=e is ApiException?e.message:'Không thể lưu địa chỉ.';});}
   finally{api?.close();if(mounted)setState(()=>working=false);}
 }
 @override Widget build(BuildContext context)=>Scaffold(appBar:AppBar(title:const Text('Cấu hình máy chủ')),body:page([
   title('Địa chỉ Backend'),gap(),panel(stack([
     TextField(controller:url,enabled:!working,keyboardType:TextInputType.url,autocorrect:false,decoration:const InputDecoration(labelText:'API base URL')),gap(8),
     sub('Máy tính: http://127.0.0.1:8000/api/v1. Điện thoại: dùng IPv4 LAN của máy chạy Backend.'),gap(),
     OutlinedButton.icon(onPressed:working?null:()=>run(false),icon:const Icon(Icons.wifi_tethering),label:const Text('Kiểm tra kết nối')),gap(8),
     FilledButton(onPressed:working?null:()=>run(true),child:const Text('Lưu địa chỉ')),
     if(working)...[gap(8),const LinearProgressIndicator()],
     if(message.isNotEmpty)...[gap(8),Text(message,style:TextStyle(color:ok?success:danger))],
   ])),gap(),sub('Chỉ lưu địa chỉ máy chủ; không lưu tài khoản, mật khẩu, PIN hay token. HTTP không mã hóa, không sử dụng trên mạng công cộng.'),
 ]));
}
