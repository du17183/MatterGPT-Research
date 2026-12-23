from pathlib import Path as P
p=P('src/catalog.py');s=p.read_text();i=s.index("terms={'P1'");j=s.index(" body=[]",i)
s=s[:i]+"""terms={'P4':'[BOFT 2024](https://arxiv.org/html/2311.06243v2)','P5':'[Fork in the Road 2025](https://www.usenix.org/conference/osdi25/presentation/chai-xiaohu)','B':'自主组合，未主张首创'}
"""+s[j:];s=s.replace('A 类迁移对应 P1–P3','本批论文来源 P4、P5').replace('安装到单个 DeviceLoop 实例，保持原 C2、随机带和发布逻辑','I11 在原发布后改变进程继承路径，I12 只改变嵌入执行。保持 C2、随机带和三槽').replace('输入提示与设备缓存，输出原始序列及缓存。','I11 的完整入口为本目录 algorithm.py，接收原共享快版流水线参数。I12 输入提示与设备缓存。两者均须保持原始序列。').replace('样本','样本')
p.write_text(s)
