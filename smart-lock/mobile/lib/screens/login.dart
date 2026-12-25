import 'package:flutter/material.dart';
import '../models/app_state.dart';
import '../widgets/ui.dart';
import 'server_config.dart';
import 'register.dart';

class LoginScreen extends StatefulWidget {
  final AppState app;
  const LoginScreen({super.key,required this.app});
  @override State<LoginScreen> createState()=>_LoginScreenState();
}
class _LoginScreenState extends State<LoginScreen>{
  final user=TextEditingController(),pass=TextEditingController();
  bool hidden=true;String error='';
  @override void dispose(){user.dispose();pass.dispose();super.dispose();}
  void login(){
    if(widget.app.loggingIn)return;
    if(user.text.trim().isEmpty||pass.text.isEmpty){setState(()=>error='Nhập tài khoản và mật khẩu.');return;}
    setState(()=>error='');
    final pw=pass.text;pass.clear();widget.app.login(user.text.trim(),pw);
  }
  @override Widget build(BuildContext context)=>Scaffold(body:page([
    gap(24),brand(large:true),gap(24),title('Đăng nhập'),sub('Kết nối máy chủ của nhóm để điều khiển khóa.'),gap(),
    panel(stack([
      TextField(controller:user,enabled:!widget.app.loggingIn,decoration:const InputDecoration(labelText:'Tài khoản',prefixIcon:Icon(Icons.person_outline)),textInputAction:TextInputAction.next),
      gap(12),TextField(controller:pass,enabled:!widget.app.loggingIn,obscureText:hidden,enableSuggestions:false,autocorrect:false,onSubmitted:(_)=>login(),
        decoration:InputDecoration(labelText:'Mật khẩu',prefixIcon:const Icon(Icons.lock_outline),suffixIcon:IconButton(tooltip:'Ẩn/hiện mật khẩu',onPressed:()=>setState(()=>hidden=!hidden),icon:Icon(hidden?Icons.visibility_outlined:Icons.visibility_off_outlined)))),
      gap(),FilledButton(onPressed:widget.app.loggingIn?null:login,child:widget.app.loggingIn?const SizedBox(height:20,width:20,child:CircularProgressIndicator(strokeWidth:2)):const Text('Đăng nhập')),
      if(error.isNotEmpty||widget.app.sessionNotice.isNotEmpty)...[gap(12),Text(error.isNotEmpty?error:widget.app.sessionNotice,style:TextStyle(color:error.isEmpty&&widget.app.sessionNotice.startsWith('Đăng ký thành công')?success:danger))],
    ])),gap(12),OutlinedButton.icon(onPressed:widget.app.loggingIn?null:()=>Navigator.push(context,MaterialPageRoute(builder:(_)=>ServerConfigScreen(app:widget.app))),icon:const Icon(Icons.dns_outlined),label:const Text('Cấu hình máy chủ')),
    gap(8),OutlinedButton.icon(onPressed:widget.app.loggingIn?null:()=>Navigator.push(context,MaterialPageRoute(builder:(_)=>RegisterScreen(app:widget.app))),icon:const Icon(Icons.person_add_outlined),label:const Text('Đăng ký')),
    gap(8),sub(widget.app.server),sub('Dùng tài khoản Backend do nhóm tạo. HTTP LAN chỉ dùng trên mạng thử nghiệm tin cậy.'),
  ]));
}
