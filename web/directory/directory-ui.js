"use strict";
const directoryDomains={2:['工业区'],3:['科研中心','科研组织'],4:['军事基地'],5:['能源设施','能源产区'],7:['机场','港口']};
function directoryCategoryLinks(id,categories){
 const counts=DIRECTORY_SUMMARY[id]?.related||{};
 return categories.filter(k=>counts[k]).map(k=>`<a class="btn" href="${esc(route('directory',{id,kind:k}))}">${esc(k)} · ${counts[k]} 条来源记录 ↗</a>`).join(' ');
}
function directoryDomainLinks(id,domain){
 const links=directoryCategoryLinks(id,directoryDomains[domain]||[]);
 return links?`<aside class="directory-domain"><h4>相关目录</h4><div class="controls">${links}</div><p class="note">按关联国家收录，跨来源可能重复，数量不代表设施总量或实力。${domain===5?"能源设施为历史库。":domain===7?"港口有效年未知。":""}</p></aside>`:'';
}
function directorySummary(id){
 const counts=DIRECTORY_SUMMARY[id]?.related||{},facilities=Object.keys(counts).filter(k=>k!=='国际组织'&&k!=='科研组织');
 return `<p>以下为关联国家的来源记录，包含批量目录与官方选例，跨来源可能重复，不能据此比较设施总量。未收录不代表没有。</p><h3>设施与产区</h3><div class="controls">${directoryCategoryLinks(id,facilities)||'<p>当前尚未收录该条目的设施目录。</p>'}</div><h3>科研组织</h3><div class="controls">${directoryCategoryLinks(id,['科研组织'])||'<p>当前尚未收录科研组织。</p>'}</div><p class="note">科研组织注册记录不等同于独立科研设施，可能包含教育、医疗和其他机构。</p><h3>国际组织联系</h3>${counts['国际组织']?`<p><a href="${esc(route('directory',{id,kind:'国际组织',relation:'host'}))}">查看 ${counts['国际组织']} 条成员关系 ↗</a></p>`:'<p>当前尚未收录成员关系。</p>'}${remoteSummary(id)}<p class="note">能源设施为历史资料，港口数据有效年未知。贸易伙伴资料目前仅覆盖日本，其他国家未以进出口总额代替伙伴关系。</p>`;
}

function remoteSummary(id){
 const r=typeof REMOTE_SENSING_SUMMARY==='undefined'?null:REMOTE_SENSING_SUMMARY[id];
 return r?`<h3>遥感观测与估计</h3><p><a class="btn" href="${esc(route('remote-sensing',{country:id}))}">${r.scenes} 条场景记录 · ${r.estimates} 个水体候选估计 ↗</a></p><p class="note">场景元数据不代表已完成影像测量。水体候选未校准，查询窗口不代表设施边界或能力。</p>`:'';
}
