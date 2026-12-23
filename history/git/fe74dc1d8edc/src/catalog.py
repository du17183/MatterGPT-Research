from assess import *
import shutil
P=B.name[-2:];b='Batch'+P
def put(name,body):
 (B/(name+'.md')).write_text(body.strip()+'\n')
def rows():
 return list(csv.reader((B/'config/ideas.tsv').open(),delimiter='\t'))
def table(head,body):
 return '|'+head+'|\n|'+'---|'*(head.count('|')+1)+'\n'+''.join('|'+ '|'.join(str(s).replace('|','∣') for s in r)+'|\n' for r in body)
def catalog():
 lit=(B/'config/papers.md').read_text(); put(b+'_Literature_Review',lit)
 terms={'P1':'[Gated Attention 2025](https://papers.neurips.cc/paper_files/paper/2025/file/904e89bb4e632e75fb47f093b620b257-Paper-Conference.pdf)','P2':'[DoRA 2024](https://proceedings.mlr.press/v235/liu24bn.html)','P3':'[TabM 2025](https://proceedings.iclr.cc/paper_files/paper/2025/file/c1ba41c694834aeef91ae161711d4939-Paper-Conference.pdf)','B':'自主组合，未主张首创'}
 body=[];diff=[];idx=[]
 for n,title,category,p,question,algo,formula,network,dist,risk,cost in rows():
  kind=read(B/n/'config.json')['kind']
  speed=kind=='speed';rel=kind=='reliability'
  data='W40–42 A0 六候选，读取声明及两条边，以原生解析拒绝为标签' if rel else '无需训练，9301 单步模型' if speed else 'W41 训练分区的 192 个重编码组成，64 个验证组成。首个零之后至 EOS 的单步后缀标签'
  infer='离线验证两边前缀失败率，校准过关后才评估线上干预' if rel else '安装到单个 DeviceLoop 实例，保持原 C2、随机带和发布逻辑' if speed else '固定训练好的读出头，在 C2 过滤之前计算下一词分数'
  goal='失败检出与概率校准' if rel else '在不改变任何输出下提高端到端吞吐' if speed else '减少固定三槽中的不合理或重复交付'
  gate='校准 Brier 低于常数且均衡准确率>60% 且召回≥70%，实际干预仍须过质量门' if rel else 'Token、KV 相同，产出不降，吞吐较六候选和快版均至少 +5%' if speed else '交付较原六候选及 MLE 各至少 +5%，各配对不减，吞吐≥原六候选 95%，质量护栏全过'
  body.append([b+'-'+n,title,category,p,terms[p],question,algo,network,formula,data,infer,cost,dist,goal,risk,f'[{n}]({n}/algorithm.py)',gate])
  diff.append([n,dist,risk])
  idx.append([f'[{n}]({n}/README.md)',kind,category,f'[{title}]({n}/algorithm.py)',f'[测试]({n}/test.py)',f'[运行]({n}/run.py)',f'[配置]({n}/config.json)'])
  (B/n/'README.md').write_text(f"""# {b}-{n} {title}

{question}。{algo}。

`{formula}`

{network}。{dist}。风险为{risk}。计算量主要项为 {cost}。

## 数据和接口

{data}。{infer}。{('输入前两边和声明特征 [B,V+3]，输出每行不合理概率。' if rel else '输入提示与设备缓存，输出原始序列及缓存。' if speed else '输入融合态 [...,512]，输出 [...,183]。仅更新本目录定义的可训练参数，骨干停止梯度。')}

## 运行

在批目录按 [复现说明](../{b}_Reproduction_Commands.md) 构建输入。以 GPU 环境解释器执行 `python -B {n}/test.py` 做 CPU 检查，`python -B {n}/run.py cuda` 运行局部试验。真实生成另由 src/screen.py 和 src/live.py 进行，独立启用一个方法。关闭时直接调用冻结的 pool_decode.py。

{gate}。以 [锁定协议](../config/protocol.json) 为准。[实验记录](record.json)。
""")
 put(b+'_20_Innovation_Catalog','# '+b+' 的 20 个独立机制\n\nD=512，V=183，T 为序列长度，B 为批量，P 为提示长。A 类迁移对应 P1–P3，B 为自行组合。成本列是增量主要项，显存、训练与采样实测见 GPU 表。各行的最终判定仍依赖正式逐组验证。\n\n'+table('编号|中英文名称|方向|来源|参考|问题|机制|改动|数学|监督|推理|增量成本|区别|目的|风险|源码|开发门',body))
 put(b+'_Novelty_Comparison','# 机制差别与失败风险\n\n'+table('编号|区别或历史边界|主要风险',diff)+'\n独立实现指可在单独目录启用和关闭，不代表已证明原创。现有结构、损失和搜索技术均须与强对照和消融分开讨论。')
 put(b+'_Implementation_Index','# 实现入口\n\n'+table('目录|类型|领域|实现|检查|启动|协议',idx)+'\n[公共接口](src/core.py)　[真实隐藏态](src/data.py)　[训练](src/fit.py)　[验证器](src/risk.py)　[候选](src/screen.py)　[上线](src/live.py)　[配对评价](src/assess.py)')
if __name__=='__main__':catalog()
