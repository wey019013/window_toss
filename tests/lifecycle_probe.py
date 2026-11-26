"""Full application single-instance and restart-with-config smoke test."""
import copy,json,logging,subprocess,sys,tempfile,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from app.services.config_service import ConfigService,DEFAULTS
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix='WindowToss-lifecycle-') as directory:
 service=ConfigService(directory);config=copy.deepcopy(DEFAULTS);config['opacity']=77;config['mouse']['distance']=145;service.save(config)
 command=[sys.executable,str(root/'main.py'),'--smoke-test','--data-dir',directory]
 first=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
 try:
  time.sleep(.6);assert first.poll() is None,'First instance failed to stay alive'
  start=time.monotonic();second=subprocess.run(command,capture_output=True,text=True,timeout=8);second_duration=time.monotonic()-start
  assert second.returncode==0,second.stderr
  assert first.poll() is None,'Second instance did not exit before original smoke timer'
  assert second_duration<1.5,second_duration
  out,err=first.communicate(timeout=8);assert first.returncode==0,err
  assert ConfigService(directory).load()['opacity']==77
  restart=subprocess.run(command,capture_output=True,text=True,timeout=8);assert restart.returncode==0,restart.stderr
  assert ConfigService(directory).load()['mouse']['distance']==145
  print(json.dumps({'single_instance_full_app':True,'second_exit_seconds':second_duration,'normal_exit':True,'restart':True,'config_preserved':True},indent=2))
 finally:
  if first.poll() is None:first.communicate(timeout=8)
