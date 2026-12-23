from catalog import *
import subprocess,hashlib
def run(*args):
 return subprocess.check_output(args,cwd=B,text=True).strip()
def hashes(root,output,include):
 paths=sorted(p for p in root.rglob('*') if p.is_file() and p!=output and not set(p.parts)&{'.git','__pycache__'} and include(p))
 with output.open('w') as f:
  for p in paths:f.write(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+str(p.relative_to(root))+'\n')
def finish():
 git=run('git','rev-parse','HEAD')
 put(b+'_Code_Integrity',f"""# 代码与数据完整性

独立 Git 的代码版本 `{git}`，封存前的研究库版本见 config/protocol.json。运行脚本从本目录加载可切换模块，借用上游冻结校验、重构和选择函数。没有写入原始权重和 R2。实验以实际读取的权重、模型、C2 快照 SHA 和 B3 返回码为核验依据。代码版本之外的运行文件均列入最终散列，Git 目录、校验清单自身和解释器缓存除外。

各 I 目录的 SHA256SUMS 覆盖自身入口、配置和本次结果摘录。共享运行库和原始数据由批清单覆盖。首轮源码索引包含 W01–39 和 W40–47 选定资料，历史大归档不在复制范围。所有来源按父目录相对位置复用。""")
 for n in names:hashes(B/n,B/n/'SHA256SUMS',lambda p:True)
 hashes(B,B/(b+'_SHA256SUMS'),lambda p:True)
if __name__=='__main__':finish()
