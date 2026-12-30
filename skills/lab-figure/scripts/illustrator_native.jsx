(function(job) {
    var old=app.userInteractionLevel, doc=null, owned=false, frames={}, recs=job.records;
    function must(x,m){if(!x)throw Error(m);}
    function near(x,y){return isFinite(x)&&isFinite(y)&&Math.abs(x-y)<.02;}
    function exact(f){return doc.fullName.fsName.toLowerCase()===f.fsName.toLowerCase();}
    function align(a){return a==="middle"?Justification.CENTER:(a==="end"?Justification.RIGHT:Justification.LEFT);}
    function shape(){
        must(doc.artboards.length===1 && doc.textFrames.length===recs.length,"Frame or board count");
        must(!doc.rasterItems.length && !doc.placedItems.length && !doc.nonNativeItems.length &&
             !doc.legacyTextItems.length && !doc.pluginItems.length && !doc.symbolItems.length,
             "Raster, placed, non-native, plugin, symbol or legacy content");
        return [doc.width,doc.height,doc.pathItems.length];
    }
    function groups(){
        // 只认可生产端声明的层级，不按位置或相邻关系重组。
        var i,j,k,g,p,seen={},items=doc.groupItems,counts={},panels=[];
        // SVG 导入器可能把生产端组名中的下划线变成空格，仅在首次新建时恢复已声明的名称。
        if(job.action==="build" && job.base.length===0 && job.panels){
            for(i=0;i<items.length;i++){
                g=items[i];
                var originalName=g.name.replace(/ /g,"_");
                if(g.name!==originalName && job.groups.hasOwnProperty("$"+originalName))g.name=originalName;
            }
        }
        for(i=0;i<items.length;i++){
            g=items[i]; k="$"+g.name;
            if(job.groups.hasOwnProperty(k)){
                must(!seen[k] && g.editable && !g.locked && !g.hidden && g.pageItems.length,"Unusable group "+k);
                seen[k]=true;
                if(!job.groups[k]){
                    for(var parent=g.parent;parent.typename==="GroupItem";parent=parent.parent)
                        must(!job.groups.hasOwnProperty("$"+parent.name),"Nested panel "+k);
                    panels.push(g);
                }
                if(job.groups[k])must(g.parent.typename==="GroupItem" && g.parent.name===job.groups[k],"Role parent "+k);
            }
        }
        for(k in job.groups)if(job.groups.hasOwnProperty(k))must(seen[k],"Missing group "+k);
        if(job.panels){
            if(job.action==="trial"){
                var bounds=[];
                for(i=0;i<panels.length;i++)bounds.push(panels[i].geometricBounds);
                for(i=0;i<panels.length;i++){
                    panels[i].translate(1.5,-1);
                    for(j=0;j<panels.length;j++){
                        var b=panels[j].geometricBounds;
                        for(var z=0;z<4;z++)must(near(b[z],bounds[j][z]+(i===j?(z%2?-1:1.5):0)),"Panel move failed");
                    }
                    panels[i].translate(-1.5,1);
                    // 最后一组复位后也核对全部边界，避免依赖下一次试移发现漂移。
                    for(j=0;j<panels.length;j++){
                        var restored=panels[j].geometricBounds;
                        for(var q=0;q<4;q++)must(near(restored[q],bounds[j][q]),"Panel restore failed");
                    }
                }
            }
            for(i=0;i<doc.pathItems.length;i++){
                p=doc.pathItems[i].parent;
                while(p.typename==="CompoundPathItem" || (p.typename==="GroupItem" && !job.groups["$"+p.name]))p=p.parent;
                must(p.typename==="GroupItem" && !!job.groups["$"+p.name],"Unassigned artwork");
                k="$"+p.name;counts[k]=(counts[k]||0)+1;
            }
            for(k in job.paths)if(job.paths.hasOwnProperty(k))must((counts[k]||0)===job.paths[k],"Path count in "+k);
        }
    }
    function style(t,r,size){
        var k,j,h=0;
        for(j=0;j<r.runs.length;j++){
            var seg=r.runs[j],font=app.textFonts.getByName(seg.face);
            must(size*seg.ratio>=7.9999,"Small glyph "+r.id);
            for(k=0;k<seg.text.length;k++,h++){
                var a=t.characters[h].characterAttributes;
                a.textFont=font;a.size=size*seg.ratio;a.baselineShift=size*seg.shift;
            }
        }
    }
    function check(t,r,v,text,original){
        must(t.kind===TextType.POINTTEXT && t.editable && !t.locked && !t.hidden && t.opacity>0 &&
             t.contents===text && t.characters.length===text.length,"Text mismatch "+r.id);
        must(t.textRange.paragraphAttributes.justification==align(r.anchor),"Justification "+r.id);
        if(job.panels){
            var par=t.parent;
            while(par.typename==="GroupItem" && par.name!==r.role)par=par.parent;
            must(par.typename==="GroupItem" && par.name===r.role,"Label group "+r.id);
        }
        var b=t.geometricBounds,p=t.anchor,m=t.matrix,a=doc.artboards[0].artboardRect;
        must(near(p[0],v[0]) && near(p[1],v[1]),"Moved anchor "+r.id);
        if(original){
            must(b[0]>=a[0]-.05 && b[1]<=a[1]+.05 && b[2]<=a[2]+.05 && b[3]>=a[3]-.05,"Outside board "+r.id);
            for(var z=0;z<4;z++)must(near(b[z],v[3+z]),"Moved bounds "+r.id);
            if(r.anchor==="middle")must(Math.abs(((b[0]+b[2])/2-p[0])*m.mValueA+
                ((b[1]+b[3])/2-p[1])*m.mValueB)<Math.max(1,v[2]*.25),"Center "+r.id);
        }
        var n=0;
        for(var j=0;j<r.runs.length;j++){
            var s=r.runs[j];
            for(var k=0;k<s.text.length;k++,n++){
                var a1=t.characters[n].characterAttributes;
                must(a1.textFont.name===s.face && a1.size>=7.9999 && near(a1.size,v[2]*s.ratio)
                    && near(a1.baselineShift,v[2]*s.shift),"Style "+r.id+" "+n);
            }
        }
    }
    function edit(t,r,v){
        // 先替换整框，再单独改每个上下标段，副本保存相同格式。
        t.contents=r.test;
        must(t.contents===r.test,"Whole-frame edit "+r.id);
        style(t,r,v[2]);
        for(var j=0;j<r.digits.length;j++){
            var pos=r.digits[j];
            t.characters[pos].contents=r.finalText.charAt(pos);
        }
        check(t,r,v,r.finalText,false);
    }
    function sample(change){
        var x=job.sample,i,p,line=null,fill=null;
        for(i=0;i<doc.pathItems.length;i++){
            p=doc.pathItems[i];
            if(!p.editable || p.hidden || p.locked || p.guides || p.clipping || !p.pathPoints.length || p.opacity<=0)continue;
            if(change){
                if(!line && p.stroked && p.strokeWidth>0)line=p;
                if(p.filled && (p.fillColor.typename==="RGBColor"||p.fillColor.typename==="CMYKColor") &&
                    (!fill || (p.area!==0 && Math.abs(p.area)<Math.abs(fill.area))))fill=p;
            }else{
                if(p.name==="NF_Stroke"||p.name==="NF_Both")line=p;
                if(p.name==="NF_Fill"||p.name==="NF_Both")fill=p;
            }
            if(change && line && fill && Math.abs(fill.area)<doc.width*doc.height*.45)break;
        }
        if(change){
            x=[0,0,0,0,0,0,0,0,0,0];
            if(line){
                var pt=line.pathPoints[0],a=pt.anchor;
                x[0]=1;x[1]=line.strokeWidth+.5;x[2]=a[0]+1.25;x[3]=a[1]-.75;
                line.strokeWidth=x[1];pt.anchor=[x[2],x[3]];line.name="NF_Stroke";
            }
            if(fill){
                var c=fill.fillColor;
                x[4]=1;
                if(c.typename==="RGBColor"){
                    x[5]=3;x[6]=c.red>120?10:235;x[7]=71;x[8]=166;
                    c.red=x[6];c.green=x[7];c.blue=x[8];
                }else{
                    x[5]=4;x[6]=c.cyan>50?5:95;x[7]=6;x[8]=58;x[9]=2;
                    c.cyan=x[6];c.magenta=x[7];c.yellow=x[8];c.black=x[9];
                }
                fill.fillColor=c;fill.name=(fill.name==="NF_Stroke"?"NF_Both":"NF_Fill");
            }
        }
        if(x[0]){
            must(line && line.stroked && near(line.strokeWidth,x[1]) &&
                near(line.pathPoints[0].anchor[0],x[2]) && near(line.pathPoints[0].anchor[1],x[3]),"Stroke/anchor persistence");
        }
        if(x[4]){
            must(fill && fill.filled,"Missing fill");
            var col=fill.fillColor;
            must(x[5]===3?(near(col.red,x[6])&&near(col.green,x[7])&&near(col.blue,x[8])):
                (near(col.cyan,x[6])&&near(col.magenta,x[7])&&near(col.yellow,x[8])&&near(col.black,x[9])),"Fill persistence");
        }
        return x;
    }
    function save(){
        var out=File(job.output),o;
        must(!out.exists,"Destination exists");
        if(job.format==="ai"){
            o=new IllustratorSaveOptions();o.pdfCompatible=true;o.compressed=true;
            doc.saveAs(out,o);must(exact(out),"AI identity");
        }else if(job.format==="pdf"){
            o=new PDFSaveOptions();o.preserveEditability=true;
            doc.saveAs(out,o);must(exact(out),"PDF identity");
        }else{
            o=new ExportOptionsSVG();o.preserveEditability=true;o.embedRasterImages=true;o.coordinatePrecision=6;
            o.embedAllFonts=false;o.fontSubsetting=SVGFontSubsetting.GLYPHSUSED;
            doc.exportFile(out,ExportType.SVG,o);
        }
        must(out.exists,"Missing output");
    }
    try{
        must(app.documents.length===0,"Open documents; leave user session untouched");
        var hasBase=job.base.length>0;
        var file=File(job.input),make=job.action==="build",trial=job.action==="trial",verify=job.action==="verify";
        must(file.exists,"Missing private copy");
        app.userInteractionLevel=UserInteractionLevel.DONTDISPLAYALERTS;
        doc=app.open(file);
        must(app.documents.length===1 && exact(file),"Document identity");owned=true;
        var dimensions=shape(),lines=[],i,j,t,key;
        if(!make)for(i=0;i<3;i++)must(near(dimensions[i],job.dimensions[i]),"Geometry drift");
        groups();
        for(i=0;i<recs.length;i++){
            t=doc.textFrames[i];key="$"+(make&&!hasBase?t.contents:t.name);
            must(!frames[key],"Duplicate frame "+key);frames[key]=t;
        }
        for(i=0;i<recs.length;i++){
            var r=recs[i],name="Label_"+r.id;
            t=frames["$"+(make&&!hasBase?r.marker:name)];
            must(t && t.kind===TextType.POINTTEXT && t.editable,"Missing point text "+r.id);
            var p=t.anchor,sz=t.characters[0].characterAttributes.size,v;
            if(make){
                if(hasBase){
                    var before=job.base[i];sz/=before.runs[0].ratio;
                    check(t,before,[p[0],p[1],sz].concat(t.geometricBounds),before.text,true);
                }
                if(!hasBase || r.changed){
                    t.contents=r.text;t.name=name;
                    style(t,r,sz);
                    t.textRange.paragraphAttributes.justification=align(r.anchor);
                    var a=t.anchor;
                    if(!near(a[0],p[0])||!near(a[1],p[1]))t.translate(p[0]-a[0],p[1]-a[1]);
                }
                v=[p[0],p[1],sz].concat(t.geometricBounds);
                lines.push(v.join(","));
            }else v=job.metrics[i];
            check(t,r,v,verify?r.finalText:r.text,!verify);
            if(trial)edit(t,r,v);
        }
        if(trial || verify)lines.push(sample(trial).join(","));
        shape();
        if(!verify)save();
        frames={};t=null;doc.close(SaveOptions.DONOTSAVECHANGES);owned=false;doc=null;
        must(!app.documents.length,"Unexpected document after close");
        return ["OK",app.version,dimensions.join(",")].concat(lines).join("|");
     }catch(e){
        var message="ERROR line "+e.line+": "+e.toString();
        if(owned && doc && app.documents.length===1 && (exact(File(job.input)) ||
                (job.output && exact(File(job.output))))){
            doc.close(SaveOptions.DONOTSAVECHANGES);owned=false;doc=null;
        }
        return (app.documents.length===0?"CLOSED ":"")+message;
    }
    finally{
        try{if(owned && doc && app.documents.length===1 && exact(File(job.input)))
            doc.close(SaveOptions.DONOTSAVECHANGES);}
        finally{app.userInteractionLevel=old;}
    }
})
