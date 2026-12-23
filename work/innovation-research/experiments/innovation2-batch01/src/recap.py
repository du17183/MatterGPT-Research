from catalog import *
def summary():
 r=list(csv.DictReader((B/f'{b}_Experiment_Results.csv').open()))
 vals=read(A/'timing_summary.json')
 dec=B/(b+'_GO_STOP_Decision.md')
 with dec.open('a') as f:
  f.write('\n## 同一完整开发面板\n\n'+table('方法|合理|唯一|联合|形成能|带隙|秒|份/分|对六 %|对固定 %',[[q['id'],q['valid'],q['unique'],q['joint'],q['eform'],q['gap'],round(float(q['seconds']),3),round(float(q['rate']),3),q['vs_six_pct'],q['vs_fixed_pct']] for q in r if q.get('count')=='4']))
  f.write(f"\n逐批计时见 [时间线](raw/timing.csv)。最后一次几何重构结束至交付的中位间隔为 {vals['tail']:.3f} 秒。此间隔含代理、排队与选择，不能作为严格可消除开销。性能因果尚需独立干预验证。\n")
  f.write('\n所有结果只支持相应短程设置。预测器、训练臂的辅助分数单独保存。显存是同进程串行峰值，库及图缓存会影响顺序，不能据此比较净模型内存。未使用独立确认或正式名单调参。\n')
 print([(x['id'],x['unique'],x['vs_six_pct'],x['status']) for x in r if x.get('count')=='4'])
if __name__=='__main__':summary()
