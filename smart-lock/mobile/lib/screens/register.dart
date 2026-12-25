import 'package:flutter/material.dart';
import '../models/app_state.dart';
import '../widgets/ui.dart';

class RegisterScreen extends StatefulWidget {
  final AppState app;
  const RegisterScreen({super.key,required this.app});
  @override State<RegisterScreen> createState()=>_RegisterScreenState();
}
class _RegisterScreenState extends State<RegisterScreen>{
  final user=TextEditingController(),pass=TextEditingController(),confirm=TextEditingController();
  bool hidden=true,hidden2=true;String error='';
  @override void dispose(){user.dispose();pass.dispose();confirm.dispose();super.dispose();}
  Future<void> register() async {
    if(widget.app.loggingIn)return;
    if(user.text.trim().isEmpty||pass.text.isEmpty||confirm.text.isEmpty){setState(()=>error='Nhập đầy đủ thông tin.');return;}
    if(pass.text!=confirm.text){setState(()=>error='Mật khẩu nhập lại không khớp.');return;}
    if(pass.text.length<6){setState(()=>error='Mật khẩu phải ít nhất 6 ký tự.');return;}
    setState(()=>error='');
    final ok = await widget.app.register(user.text.trim(),pass.text,confirm.text);
    if(mounted&&ok){Navigator.pop(context);}
  }
  @override Widget build(BuildContext context)=>AnimatedBuilder(
    animation:widget.app,
    builder:(context,_)=>Scaffold(body:page([
      gap(24),brand(large:true),gap(24),title('Đăng ký'),sub('Tạo tài khoản mới để điều khiển khóa.'),gap(),
      panel(stack([
        TextField(controller:user,enabled:!widget.app.loggingIn,decoration:const InputDecoration(labelText:'Tài khoản',prefixIcon:Icon(Icons.person_outline)),textInputAction:TextInputAction.next),
        gap(12),TextField(controller:pass,enabled:!widget.app.loggingIn,obscureText:hidden,enableSuggestions:false,autocorrect:false,onSubmitted:(_)=>FocusScope.of(context).nextFocus(),
          decoration:InputDecoration(labelText:'Mật khẩu',prefixIcon:const Icon(Icons.lock_outline),suffixIcon:IconButton(tooltip:'Ẩn/hiện mật khẩu',onPressed:()=>setState(()=>hidden=!hidden),icon:Icon(hidden?Icons.visibility_outlined:Icons.visibility_off_outlined)))),
        gap(12),TextField(controller:confirm,enabled:!widget.app.loggingIn,obscureText:hidden2,enableSuggestions:false,autocorrect:false,onSubmitted:(_)=>register(),
          decoration:InputDecoration(labelText:'Nhập lại mật khẩu',prefixIcon:const Icon(Icons.lock_outline),suffixIcon:IconButton(tooltip:'Ẩn/hiện mật khẩu',onPressed:()=>setState(()=>hidden2=!hidden2),icon:Icon(hidden2?Icons.visibility_outlined:Icons.visibility_off_outlined)))),
        gap(),FilledButton(onPressed:widget.app.loggingIn?null:register,child:widget.app.loggingIn?const SizedBox(height:20,width:20,child:CircularProgressIndicator(strokeWidth:2)):const Text('Đăng ký')),
        if(error.isNotEmpty||widget.app.sessionNotice.isNotEmpty)...[gap(12),Text(error.isNotEmpty?error:widget.app.sessionNotice,style:const TextStyle(color:danger))],
      ])),gap(12),OutlinedButton.icon(onPressed:widget.app.loggingIn?null:()=>Navigator.pop(context),icon:const Icon(Icons.arrow_back),label:const Text('Quay lại đăng nhập')),
    ])),
  );
}