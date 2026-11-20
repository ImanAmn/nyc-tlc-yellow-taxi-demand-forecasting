"""Run Phase 2 gates, preserving Phase 1 files and logging actual commands."""
import argparse,datetime,importlib.metadata,json,platform,subprocess,sys
from pathlib import Path
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--input',required=True);parser.add_argument('--config',default='configs/phase2.json');a=parser.parse_args()
    out=Path(json.loads(Path(a.config).read_text())['output']);out.mkdir(parents=True,exist_ok=True)
    versions={'python':platform.python_version()}
    for name in ['pandas','pyarrow','numpy','scipy','scikit-learn','matplotlib','reportlab','pypdf','threadpoolctl','seaborn','joblib']:
        versions[name]=importlib.metadata.version(name)
    (out/'environment.txt').write_text('\n'.join(f'{k}=={v}' for k,v in versions.items())+'\n')
    commands=[
        [sys.executable,'scripts/phase2_verify_data.py','--input',a.input],
        [sys.executable,'scripts/phase2_prepare.py','--input',a.input,'--config',a.config],
        [sys.executable,'scripts/phase2_validate.py','--input',a.input,'--config',a.config,'--preparation-only'],
        [sys.executable,'scripts/phase2_patterns.py','--config',a.config],
        [sys.executable,'scripts/phase2_validate.py','--input',a.input,'--config',a.config],
        [sys.executable,'scripts/build_phase2_report.py','--config',a.config],
        [sys.executable,'scripts/phase2_validate.py','--input',a.input,'--config',a.config,'--report']]
    with (out/'run_log.txt').open('w', encoding='utf8') as log:
        log.write('Executed Phase 2 gates; real subprocess output follows.\n')
        for cmd in commands:
            log.write('\nUTC: '+datetime.datetime.now(datetime.timezone.utc).isoformat()+'\nCOMMAND: '+json.dumps(cmd)+'\n');log.flush()
            result=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
            log.write(result.stdout+'\nEXIT: '+str(result.returncode)+'\n');log.flush()
            print(Path(cmd[1]).name,'exit',result.returncode,flush=True)
            if result.returncode: print(result.stdout);sys.exit(result.returncode)
    print('All Phase 2 gates executed successfully')
if __name__=='__main__':main()
