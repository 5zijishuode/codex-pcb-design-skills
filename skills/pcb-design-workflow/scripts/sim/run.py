"""One entry point. Run explicitly configured analyses, then create an offline HTML report."""
import argparse,hashlib,html,datetime,traceback,subprocess
from common import *
escape=lambda s:html.escape(str(s),quote=True)
keys={'electrothermal':'电热耦合','transient':'开关瞬态','si':'高速信号完整性','cfd3d':'三维风冷与稳态结温','junction':'瞬态结温','em3d':'三维电磁模型提取','enclosure':'机箱湍流与强迫通风','natural':'自然对流散热','sparams':'PCB 宽带 S 参数','emc':'辐射发射估算','conducted':'传导干扰频谱','rs':'射频辐射抗扰度','cs':'射频传导抗扰度','esd':'静电放电','eft':'电快速瞬变脉冲群','surge':'组合波浪涌'}
from bilingual import sample_name

EXCEEDED = '超过限值'


def render(folder, record, lang):
    t = english if lang == 'en' else str
    sample = sample_name if lang == 'en' and record['demo'] else str
    def plot(name):
        return name.replace('.png', '.en.png') if lang == 'en' else name

    intro=t('示例使用独立模型和假设参数，仅用于验证工具。') if record['demo'] else t('计算依据为指定配置和模型。请结合边界条件和额定值复核。')
    exceeds=[t(keys[k]) for k,v in record['jobs'].items() if v['status']==EXCEEDED]
    failed=[t(keys[k]) for k,v in record['jobs'].items() if 'error' in v]
    if exceeds:intro+=t('<p>超过已输入限值的项目有 ')+ t('、').join(exceeds)+t('。</p>')
    if failed:intro+=t('<p>未完成的项目有 ')+t('、').join(failed)+t('。</p>')
    if record.get('conditions'):intro+=t('<p>抗扰度仅作模型预评估。电气限值与设备功能判据需分别核对。</p>')
    sections=[]
    for key,job_title in keys.items():
        title=t(job_title)
        row=record['jobs'].get(key)
        if not row:continue
        s=f'<section><h2>{escape(title)} <small>{escape(t(row["status"]))}</small></h2>'
        if 'error' in row:
            sections.append(s+f'<p>{escape(t(row["error"]))}</p></section>');continue
        r=row['result'];plots=[];links=[]
        if key=='electrothermal':
            s+=f'<strong>{r["peak_board_C"]:.2f} °C</strong> {t("最高板温")}　　{t("温升")} {r["rise_C"]:.2f} °C　　{t("铜损")} {r["copper_W"]*1000:.2f} mW'
            s+=f'<p>{t("表面对流散热")} {r["convection_W"]:.5g} W　·　{t("外加热源")} {r["external_W"]:.5g} W　·　{t("迭代")} {len(r["history"])} {t("次")}　·　{t("末次温差")} {r["history"][-1]["max_delta_C"]:.4g} °C</p>'
            s+=t('<table><tr><th>网络</th><th>最大端点压降</th><th>铜损</th><th>数值残差</th></tr>')
            for v in r['dc']:
                s+=f'<tr><td>{escape(v["net"])}</td><td>{v["drop_mV"]:.3f} mV</td><td>{v["loss_W"]:.5f} W</td><td>{v["residual"]:.2g}</td></tr>'
            s+=t('</table><p>色阶从全板最低温到最高温。采用分层等效导热和双面对流边界，未求芯片结温、风场或热瞬态。</p>')
            plots=['temperature.png'];links=[p.name for p in sorted((folder/key).glob('layer-*.csv'))]
        if key=='transient':
            s+=f'<p>{r["samples"]:,} {t("个时间点")}　·　{t("统计区间")} {r["measure_from_s"]*1e6:.6g} {t("至")} {r["stop_s"]*1e6:.6g} µs</p>'
            s+=t('<table><tr><th>探针</th><th>最小</th><th>最大</th><th>峰峰值</th><th>平均值</th><th>有效值</th></tr>')
            for v,x in r['probes'].items():
                s+=f'<tr><td>{escape(v)} / {x["unit"]}</td>'+''.join(f'<td>{x[m]:.6g}</td>' for m in ('min','max','pp','mean','rms'))+'</tr>'
            s+=t('</table><p>结果依赖网表中的开关模型、负载与寄生。核对电流参考方向和观察窗口，尖峰需缩小步长复验。</p>')
            plots=['transient.png'];links=['wave.csv','ngspice.log','run.cir']
            for line in r['warnings']:s+='<p>'+escape(t(line))+'</p>'

        if key=='cfd3d':
            s+=f'<strong>{r["peak_board_C"]:.2f} °C</strong> {t("最高板温")}　·　{t("入口平均流速")} {r["inlet_m_s"]:.5g} m/s　·　{t("峰值")} {r["max_m_s"]:.5g} m/s'
            s+=f'<p>{t("稳态层流")}　/　{t("网格")} {" × ".join(map(str,r["grid"]))}　·　{t("迭代")} {r["iterations"]} {t("次")}　·　{t("速度相对变化")} {r["relative_change"]:.3g}　·　{t("面通量修正")} {100*r["face_correction"]:.3g}%</p>'
            s+=f'<p>{t("发热")} {r["input_W"]:.5g} W　·　{t("空气带走")} {r["air_W"]:.5g} W　·　{t("底面对流")} {r["bottom_W"]:.5g} W　·　{t("热平衡相对误差")} {r["balance_rel"]:.3g}</p>'
            s+=t('<table><tr><th>器件</th><th>结温</th><th>壳温</th><th>通过板 / 壳</th><th>结温裕量</th></tr>')
            for ch in r['chips']:
                margin=t('未设限') if ch['margin_C'] is None else f'{ch["margin_C"]:.2f} °C'
                s+=f'<tr><td>{escape(ch["ref"])}</td><td>{ch["junction_C"]:.2f} °C</td><td>{ch["case_C"]:.2f} °C</td><td>{ch["board_W"]:.4g} / {ch["case_W"]:.4g} W</td><td>{margin}</td></tr>'
            s+=t('</table><p>矩形板与封装等效块，恒物性、周期流动、定入口温度。忽略浮力、辐射、湍流和机箱泄漏。图中流速剖面的灰区为固体。</p>')
            plots=['duct.png'];links=['duct.vtk']
        if key=='junction':
            margin=t('未设限') if r['margin_C'] is None else f'{r["margin_C"]:.2f} °C'
            s+=f'<strong>{r["peak_C"]:.2f} °C</strong> {escape(r["ref"])} {t("峰值结温")}　·　{t("峰值时刻")} {r["peak_s"]:.4g} s　·　{t("结温裕量")} {margin}'
            s+=f'<p>{t("双热阻和单结热容模型，时间常数")} {r["tau_s"]:.4g} s{t("。板温与壳温由每段工况分别指定。")}</p>'
            plots=['junction.png'];links=['junction.csv']
        if key=='em3d':
            s+=f'<strong>{len(r["layers"])} {t("层铜")}</strong>　{r["holes"]} {t("个孔")}　·　{r["ports"]} {t("个端口")}　·　{t("板框面积")} {r["board_area_mm2"]:.5g} mm²'
            s+=f'<p>{t("网格线")} {" × ".join(map(str,r["mesh"]))}　·　{t("黄色为铜，深色为板材。按层显示，孔壁另存于三维模型。")}</p>'
            plots=['layers.png'];links=['geometry.json','geometry.xml','csx.log']
            if r['ports']:links.append('model.xml')
            if r['solver']:
                s+=t('<p>openEMS 完成带限激励时域计算。第一个端口激励，其他端口按指定阻抗终接。波形仅用于核对模型响应。</p>')
                links.extend(['solve.log']+sorted(x.name for x in (folder/key).glob('port_*')))
                if (folder/key/'ports.png').exists():plots.append('ports.png')

        if key in ('enclosure','natural'):
            s+=f'<strong>{escape(r["model"])} · LES</strong>　{t("网格")} {" × ".join(map(str,r["grid"]))}　·　{t("发热")} {r["input_W"]:.4g} W　·　{t("送风")} {3600*r["supply_m3_s"]:.4g} m³/h'
            s+=t('<table><tr><th>空气测点</th><th>均温 / 峰温 °C</th><th>平均速率 m/s</th><th>速率脉动 RMS m/s</th></tr>')
            for a in r['air']:
                s+=f'<tr><td>{escape(sample(a["name"]))}</td><td>{a["mean_C"]:.2f} / {a["peak_C"]:.2f}</td><td>{a["speed_m_s"]:.4g}</td><td>{a["rms_fluctuation_m_s"]:.4g}</td></tr>'
            s+=f'</table><p>{t("通风口平均质量流量不平衡率")} {r["mass_imbalance"]*100:.3g}%　·　{t("前后半统计窗均温最大差")} {r["window_delta_C"]:.3g} °C</p>'
            for a in r['walls']:s+=f'<p>{escape(sample(a["name"]))} {t("受热面中心均温")} {a["mean_C"]:.2f} °C　·　{t("峰值")} {a["peak_C"]:.2f} °C</p>'
            plots=['case.png'];links=['case.fds','case.smv','case_devc.csv','case.out','mapping.json','solver.log']
        if key=='sparams':
            s+=f'<strong>{r["ports"]} {t("端口")}　{r["start_Hz"]/1e9:g}–{r["end_Hz"]/1e9:g} GHz</strong>　·　{r["points"]} {t("点")}　·　{r["bands"]} {t("个激励频带")}'
            s+=f'<p>{t("最大奇异值")} {r["peak_sigma"]:.6f}　·　{t("最大互易性偏差")} {r["reciprocity_error"]:.4g}　·　{t("参考阻抗")} {r["ohm"]:g} Ω{t("。图示第一列，完整矩阵见")} Touchstone{t("。")}</p>'
            plots=['network.png'];links=[r['file'],'network.csv','geometry.json']
        if key=='emc':
            s+=f'<strong>{r["distance_m"]:g} m</strong>　{t("端口")} {r["drive_port"]} {t("激励")}　·　{t("最大方向积分偏差")} {100*r["worst_integral_error"]:.3g}%'
            s+=t('<table><tr><th>频率 GHz</th><th>采样峰值 dBµV/m</th><th>θ / φ</th><th>辐射功率 / 入射功率</th></tr>')
            for v in r['points']:
                s+=f'<tr><td>{v["Hz"]/1e9:.5g}</td><td>{v["peak_dBuV_m"]:.2f}</td><td>{v["theta_deg"]:g}° / {v["phi_deg"]:g}°</td><td>{100*v["radiated_fraction"]:.3g}%</td></tr>'
            s+='</table>';plots=['field.png'];links=['farfield.csv','geometry.json']
        if key=='conducted':
            s+=f'<strong>{r["peak_dBuV"]:.2f} dBµV</strong>　{t("接收端")} {escape(r["receiver"])}　·　{t("最高谱线")} {r["peak_Hz"]/1e6:.6g} MHz　·　{t("频点间隔")} {r["bin_Hz"]:.5g} Hz'
            plots=['spectrum.png'];links=['spectrum.csv','run.cir','ngspice.log','wave.csv']
        if key in ('junction','cfd3d','em3d','enclosure','natural','sparams','emc','conducted'):

            for line in r.get('warnings',[]):s+='<p>'+escape(t(line))+'</p>'
        if key=='si':
            s+=f'<strong>{r["at_Hz"]*1e-9:.4g} GHz</strong>　{t("插损")} {r["insertion_loss_dB"]:.3f} dB　·　{t("回波损耗")} {r["return_loss_dB"]:.3f} dB　·　{t("群时延")} {r["group_delay_ns"]:.4g} ns'
            s+=f'<p>{t("通道")} {escape(r["mode"])}　·　{t("参考阻抗")} {r["ref_ohm"]:g} Ω　·　{t("频点")} {r["points"]}　·　{t("最大奇异值")} {r["peak_singular_value"]:.6g}</p>'
            if not r['passive_sampled']:s+=t('<p>采样数据不满足无源条件，复核模型和校准。</p>')
            plots=['channel.png'];links=['channel.csv']
            for line in r.get('warnings',[]):s+='<p>'+escape(t(line))+'</p>'
            if 'eye' in r:
                s+=f'<p>PRBS7 {t("最优采样点垂直眼开度")} {r["eye"]["vertical_opening_V"]:.4g} V{t("。采用匹配终端和高斯边沿，未加入接收机、随机抖动、均衡或噪声。没有做协议合规判定。")}</p>'
                plots.append('eye.png');links.append('eye.csv')

        if key in ('cs','rs','esd','eft','surge'):
            cfg=record['conditions'][key]
            flag=lambda b:t('<b style="color:#ae351a">超限</b>') if b else t('范围内')
            if key in ('cs','rs'):
                if key=='rs':
                    s+=f'<p>{t("入射场")} {r["field_V_m_rms"]:g} V/m RMS　·　{t("最大空场幅度误差")} {100*max(v["empty_error"] for v in r["results"]):.3g}%</p>'
                    links=[f'angle{i+1}.csv' for i in range(len(cfg['incidence']))]+['geometry.json']
                else:
                    s+=f'<p>{t("节点")} {escape(cfg["pin"])} → {escape(cfg["return"])}　·　{t("开路")} {cfg["open_V_rms"]:g} V RMS　·　{t("源阻抗")} {cfg["source_ohm"]:g} Ω　·　{r["points"]} {t("点")}</p>'
                    links=['rf.csv','run.cir','solver.log']
                s+=t('<table><tr><th>端口或探针</th><th>响应最大值</th><th>频率</th><th>有效值上限</th><th>判断</th></tr>')
                for v in r['results']:
                    if key=='rs':name=f'{v["case"]} · {t("端口")} {v["port"]}';val=v['V_rms'];lim=v['limit_V_rms'];unit='V'
                    else:name=v['probe'];val=v['peak'];lim=v['limit'];unit='V' if name.startswith('v') else 'A'
                    decision=t('未设限') if lim is None else flag(v['exceeded'])
                    if v['exceeded']:decision+=f' · {t("超出约")} {val-float(lim):.3g} {unit}'
                    s+=f'<tr><td>{escape(name)}</td><td>{val:.5g} {unit}</td><td>{v["Hz"]*1e-6:.6g} MHz</td><td>{escape(lim) if lim is not None else "—"}</td><td>{decision}</td></tr>'
                s+='</table>';plots=['rf.png']
            else:
                s+=f'<p>{t("注入")} {escape(cfg["pin"])} → {escape(cfg["return"])}　·　{t("激励档位")} {cfg["level_V"]:g} V　·　{t("基于输入网表的端口级试算")}</p>'
                if key=='surge':s+=f'<p>{t("附加阻抗")} {cfg["additional_ohm"]:g} Ω{t("。优先复核保护器件的动态钳位电压、串联阻抗和回流路径，再用同一工况复算。")}</p>'
                if key=='eft':s+=f'<p>{t("脉冲频率")} {cfg["rate_Hz"]/1e3:g} kHz　·　{t("群周期")} {cfg["burst_period_s"]:g} s　·　{t("源阻抗")} {cfg["source_ohm"]:g} Ω</p>'
                for case in r['cases']:
                    name=t('正极性') if case['polarity']>0 else t('负极性')
                    s+=f'<h3>{name} · {case["samples"]:,} {t("个采样点")}</h3><table><tr><th>{t("探针")}</th><th>{t("最小值")}</th><th>{t("最大值")}</th><th>{t("下限")} / {t("上限")}</th><th>{t("判断")}</th></tr>'
                    for v in case['probes']:
                        lim=v['limits'];decision=flag(v['exceeded']) if lim else t('未设限')
                        if v['exceeded']:
                            delta=max(0,v['maximum']-lim['max']) if lim.get('max') is not None else 0
                            if lim.get('min') is not None:delta=max(delta,lim['min']-v['minimum'])
                            decision+=f' · {t("超出约")} {delta:.3g} {v["unit"]}'
                        label=t('注入电流') if v['probe']=='i(v__emsense)' else escape(v['probe'])
                        s+=f'<tr><td>{label} ({v["unit"]})</td><td>{v["minimum"]:.5g}</td><td>{v["maximum"]:.5g}</td><td>{escape(lim.get("min","—"))} / {escape(lim.get("max","—"))}</td><td>{decision}</td></tr>'
                    s+='</table>'
                    for v in case['energy']:
                        lim=v['limit_J'];decision=t('未设限') if lim is None else f'{t("上限")} {lim:.4g} J　'+flag(v['exceeded'])
                        s+=f'<p>{escape(v["part"])}　{t("峰值功率")} {v["peak_W"]:.5g} W　·　{t("正功积分")} {v["positive_J"]:.5g} J　·　{decision}</p>'
                    subdir=case['folder']
                    s+=f'<img src="{key}/{subdir}/{plot("stress.png")}" alt="{name}{t("波形")}">'
                    links.extend([subdir+'/'+x for x in ('source.csv','wave.csv','run.cir','solver.log')])
            for line in r['warnings']:s+='<p>'+escape(t(line))+'</p>'
        for f in plots:s+=f'<img src="{key}/{plot(f)}" alt="{title}">'
        s+='<nav>'+''.join(f'<a href="{key}/{f}">{f}</a>' for f in links+['result.json'])+'</nav>'
        sections.append(s+'</section>')
    style="""body{background:#eff4f6;color:#183444;font:16px/1.65 'Microsoft YaHei',sans-serif;margin:0 auto;padding:40px 18px;max-width:1050px}header,section{overflow-x:auto;border-radius:16px;padding:25px 34px;margin-bottom:20px;background:white}header{background:#102f42;color:#fff}h1,h2{margin:5px 0 14px}small{display:inline-block;color:#006b66;font-size:15px;padding:8px}strong{color:#06635d;font-size:24px}a{color:#006b66;display:inline-block;margin-right:18px}header a{color:#a4ece2}img{display:block;width:100%;margin:18px 0}table{border-collapse:collapse;width:100%}td,th{text-align:left;border-bottom:1px solid #d7e3e8;padding:9px 7px}p{overflow-wrap:anywhere} @media print{section{break-inside:avoid}body{padding:0}}"""

    prefix = t('示例验证 · ') if record['demo'] else ''
    title = escape(prefix + sample(record['title']))
    langtag = 'zh-CN' if lang == 'zh' else 'en'
    switch = ('<nav aria-label="Language"><a lang="en" href="report.en.html">English</a>'
              '<a lang="zh-CN" href="report.zh.html">简体中文</a></nav>')
    note = t('完成计算不代表达到限值。没有输入工程阈值的项目只报告数值。')
    return (f'<!doctype html><html lang="{langtag}"><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width"><title>{title}</title>'
            f'<style>{style}</style><header>{switch}Codex PCB · {escape(folder.name)}'
            f'<h1>{title}</h1>{intro}<p>{note}</p>'
            f'<a href="summary.json">{t("检查记录")}</a><a href="inputs.json">{t("输入配置")}</a>'
            '</header>'+''.join(sections)+'</html>')


def report(folder, record, language="auto"):
    selected = resolve(language)
    for lang in ("zh", "en"):
        page = render(folder, record, lang)
        (folder / f"report.{lang}.html").write_text(page, encoding="utf8")
        if lang == selected:
            (folder / "report.html").write_text(page, encoding="utf8")


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    choose=ap.add_mutually_exclusive_group(required=True)
    choose.add_argument('--demo',action='store_true')
    choose.add_argument('--config',type=Path)
    ap.add_argument('--open',action='store_true');ap.add_argument('--only',choices=list(keys))
    ap.add_argument('--lang',choices=['auto','zh','en'],default='auto',help='Report language / 报告语言')
    a=ap.parse_args()
    lang=resolve(a.lang)
    t=english if lang=='en' else str
    source=(ROOT/'examples/demo/simulation.json' if a.demo else a.config).resolve(strict=True)
    base=source.parent;cfg=json.loads(source.read_text(encoding='utf-8-sig'))
    must(set(cfg)<=set(keys)|{'title'},'unknown task keys')
    jobs=[k for k in keys if k in cfg and (a.only is None or a.only==k)]
    must(jobs,'no applicable simulations')
    folder=ROOT/'reports'/datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    folder.mkdir(parents=True)
    save(folder/'inputs.json',cfg)
    record=dict(title=str(cfg.get('title',base.name)),demo=source.is_relative_to((ROOT/'examples').resolve()),source=str(source),conditions={k:cfg[k] for k in jobs if k in ('cs','rs','esd','eft','surge')},jobs={})
    code=0
    import importlib
    for k in jobs:
        sub=folder/k;sub.mkdir()
        try:
            print(t('正在计算'),t(keys[k]),flush=True)
            c=cfg[k];sources=[(base/c[x]).resolve(strict=True) for x in ['board','netlist','touchstone'] if x in c]
            if 'board' in c:
                for ext in ['.kicad_pro','.kicad_dru']:
                    p=sources[0].with_suffix(ext)
                    if p.is_file():sources.append(p)
            def hashes():return {str(f):hashlib.sha256(f.read_bytes()).hexdigest() for f in sources}
            first=hashes()
            result=importlib.import_module('signal_si' if k=='si' else k).run(c,base,sub)
            must(first==hashes(),'input changed during simulation')
            save(sub/'result.json',result)
            exceed=result.get('over_budget')
            warning=result.get('warnings') or result.get('passive_sampled') is False
            if exceed:code=max(code,1)
            if k=='si' and 'eye' in c and 'eye' not in result:code=2
            record['jobs'][k]=dict(status='超过限值' if exceed else '有提示待查' if warning else '计算完成',sha256=first,result=result)
        except Exception as err:
            code=2;record['jobs'][k]=dict(status='未验证',error=str(err))
            (sub/'error.log').write_text(traceback.format_exc(),encoding='utf8')
            print(t('未验证'),k,t(str(err)),file=sys.stderr)
    record['exit_code']=code
    record['language']=lang
    for job in record['jobs'].values():
        job['status_en']=english(job['status'])
        if 'error' in job:job['error_en']=english(job['error'])
        job['warnings_en']=[english(w) for w in job.get('result',{}).get('warnings',[])]
    save(folder/'summary.json',record);report(folder,record,lang)
    print(folder/'report.html',flush=True)
    if a.open:os.startfile(str(folder/'report.html'))
    return code
if __name__=='__main__':sys.exit(main())
