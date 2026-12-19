// Typeset covers from measured pitch and reviewed notes. Native macOS, no network or uploads.
import AppKit
import CoreText
import Foundation

struct Copy: Decodable {
    let artist, song, focus, category, title, comment, alt: String
    let paragraphs, tags: [String]
    let movie: String?
}
struct Issue: Decodable {
    let episode, trace, mode: String
    let slices,notes:[[Double]]
    let duration: Double
    let cues: [Double]
    let zh: Copy?
    let en: Copy?
}
let fm = FileManager.default
let cream = NSColor(srgbRed: 1, green: 0.973, blue: 0.923, alpha: 1)
let gold = NSColor(srgbRed: 1, green: 0.812, blue: 0.538, alpha: 1)
let ink = NSColor(srgbRed: 0.018, green: 0.029, blue: 0.050, alpha: 1)
struct Invalid: LocalizedError {
    let why: String
    init(_ message: String) {why=message}
    var errorDescription: String? { why }
}
func require(_ ok: Bool,_ message: String) throws {
    if !ok { throw Invalid(message) }
}
func validate(_ c: Copy) throws {
    let lines=[c.artist,c.song,c.focus,c.category,c.title]
    try require(lines.allSatisfy{ !$0.contains("\n") && !$0.contains("{{") },"Use one line per display field.")
    let fields=lines+[c.comment,c.alt]+c.paragraphs
    try require(!c.paragraphs.isEmpty && fields.allSatisfy{
        !$0.trimmingCharacters(in:.whitespacesAndNewlines).isEmpty
    }, "Supply individual paragraphs and nonempty fields.")
    try require(!c.tags.isEmpty && Set(c.tags.map{$0.lowercased()}).count==c.tags.count &&
        c.tags.allSatisfy{ !$0.isEmpty && !$0.contains("#") && !$0.contains("＃") && $0.rangeOfCharacter(from:.whitespacesAndNewlines)==nil },
        "Supply unique bare tags without # or spaces.")
}

struct Sample {
    let t,pitch:Double
}
struct Trace {
    let rows:[Sample]
    let windows:[[Double]]
    let notes:[[Double]]
    let low,high:Double
    init(_ issue:Issue,_ sheet:URL) throws {
        windows=issue.slices
        notes=issue.notes
        try require(windows.count==(issue.mode=="compare" ? 2 : 1),"Choose one continuous interval or a pair to compare.")
        var end=0.0
        for r in windows {
            try require(r.count==2 && r[0]>=end && r[1]<=issue.duration && r[1]-r[0]>=0.08,"Check the order and duration of the display windows.")
            end=r[1]
        }
        for (i,q) in issue.cues.enumerated() {
            let window=windows[windows.count==2 ? i : 0]
            try require(q>=window[0]-0.051 && q<window[1],"Replay time falls outside its plot.")
        }
        let total=windows.reduce(0.0){$0+$1[1]-$1[0]}
        try require(windows.allSatisfy{($0[1]-$0[0])/total>=0.2},"Choose more balanced comparison lengths.")
        end=0
        for r in notes {
            try require(r.count==3 && r[0]>=end && r[1]>r[0] && r[1]<=issue.duration && r[2].rounded()==r[2] && (12...120).contains(r[2]),"Check MIDI key and boundaries.")
            try require(windows.contains(where:{$0[0]<r[1] && $0[1]>r[0]}),"Use only MIDI notes visible on this cover.")
            end=r[1]
        }
        let url=URL(fileURLWithPath:issue.trace,relativeTo:sheet.deletingLastPathComponent()).standardizedFileURL
        let lines=try String(contentsOf:url,encoding:.utf8).split(whereSeparator:{$0.isNewline})
        guard let header=lines.first else {throw Invalid("Empty measurement file.")}
        let keys=header.split(separator:",").map(String.init)
        guard let ti=keys.firstIndex(of:"relative_s") ?? keys.firstIndex(of:"edit_s"),
              let fi=keys.firstIndex(of:"f0_hz") ?? keys.firstIndex(of:"contour_hz") else {
            throw Invalid("Use a measurement CSV with relative_s and f0_hz.")
        }
        var out:[Sample]=[]
        var last = -1.0
        for line in lines.dropFirst() {
            let r=line.split(separator:",",omittingEmptySubsequences:false)
            guard r.count>max(ti,fi), let t=Double(r[ti]),t.isFinite,t>last else {throw Invalid("Check measurement time order.")}
            last=t
            let v=r[fi]
            if v.isEmpty || v.lowercased()=="nan" {continue}
            guard let hz=Double(v),hz.isFinite,hz>=20,hz<=4000 else {throw Invalid("Check pitch values.")}
            if windows.contains(where:{t >= $0[0] && t < $0[1]}) {
                out.append(Sample(t:t,pitch:69+12*log2(hz/440)))
            }
        }
        for r in windows {
            let part=out.filter{$0.t>=r[0] && $0.t<r[1]}
            try require(part.count>=5 && zip(part,part.dropFirst()).contains(where:{$1.t-$0.t<0.008}),"No usable 5 ms measurements in one of the selected regions.")
        }
        rows=out
        let levels=out.map{$0.pitch}+notes.map{$0[2]}
        let lo=levels.min()!,hi=levels.max()!
        let middle=(lo+hi)/2
        let span=max(3.4,(hi-lo)*1.39)
        low=middle-span/2
        high=middle+span/2
    }
}

func name(_ raw:Double)->String {
    let i=Int(raw)
    return ["C","C♯","D","D♯","E","F","F♯","G","G♯","A","A♯","B"][i%12]+String(i/12-1)
}

enum Shape: String,CaseIterable {
    case portrait="3x4",square="1x1",wide="16x9"
    var w: Int {self == .wide ? 1920 : 1080}
    var h: Int {self == .portrait ? 1440 : 1080}
}
struct Layout {
    let shape: Shape
    let issue: Issue
    let cn: Bool
    let c: Copy
    var w: CGFloat {CGFloat(shape.w)}
    var h: CGFloat {CGFloat(shape.h)}
    var square: Bool {shape == .square}
    var wide: Bool {shape == .wide}
    var ctx: CGContext {NSGraphicsContext.current!.cgContext}

    // All measurements below are in points from the top of the poster.
    func line(_ x:CGFloat,_ y:CGFloat,_ x2:CGFloat,_ y2:CGFloat,_ stroke:CGFloat,_ col:NSColor) {
        ctx.setStrokeColor(col.cgColor)
        ctx.setLineWidth(stroke)
        ctx.move(to:CGPoint(x:x,y:h-y))
        ctx.addLine(to:CGPoint(x:x2,y:h-y2))
        ctx.strokePath()
    }
    func role(_ text:String, _ font:String, _ size:CGFloat, _ track:CGFloat, _ col:NSColor) -> CTLine {
        let f=NSFont(name:font,size:size) ?? NSFont.systemFont(ofSize:size,weight:.semibold)
        let a=NSAttributedString(string:text,attributes:[.font:f,.kern:track,.foregroundColor:col])
        return CTLineCreateWithAttributedString(a)
    }
    @discardableResult
    func type(_ txt:String,_ font:String,_ size:CGFloat,_ x:CGFloat,_ y:CGFloat,_ col:NSColor,
              _ track:CGFloat=0, width:CGFloat=9999, right:Bool=false) throws -> CGFloat {
        var pt=min(size,size*width/max(1,CTLineGetBoundsWithOptions(role(txt,font,size,track,col),[.useGlyphPathBounds]).width)+1)
        while pt>=size*0.72 {
            let l=role(txt,font,pt,track,col)
            let b=CTLineGetBoundsWithOptions(l,[.useGlyphPathBounds])
            if b.width <= width {
                ctx.textMatrix = .identity
                ctx.textPosition=CGPoint(x:x-(right ? b.maxX : b.minX),y:h-y-b.midY)
                CTLineDraw(l,ctx)
                return b.width
            }
            pt-=1
        }
        throw Invalid("Shorten the following text to preserve thumbnail legibility — "+txt)
    }
    func header() throws {
        let left:CGFloat=wide ? 94 : 66, y:CGFloat=square ? 69 : 80
        // Six offset ellipses echo the mark in the approved films.
        for i in 0..<6 {
            ctx.saveGState()
            ctx.translateBy(x:left+20+CGFloat(i)*8.8,y:h-y)
            ctx.rotate(by:CGFloat.pi*31/180)
            ctx.setStrokeColor(gold.cgColor)
            ctx.setLineWidth(2.25)
            let rx=11.5+CGFloat(i)*0.62,ry=28-CGFloat(i)*1.35
            ctx.strokeEllipse(in:CGRect(x:-rx,y:-ry,width:rx*2,height:ry*2))
            ctx.restoreGState()
        }
        try type("DRIFTER","Baskerville-SemiBold",45,left+103,y,cream,4)
        let right=w-left
        try type(issue.episode,"Menlo-Bold",32,right,y,gold,1,width:77,right:true)
        line(right-103,y-16,right-103,y+16,1.6,gold.withAlphaComponent(0.74))
        try type("VOCAL SCOPE","Baskerville",30,right-134,y,cream,3,right:true)
    }
    var silver:NSColor { NSColor(srgbRed:0.65,green:0.71,blue:0.77,alpha:1) }
    func chart(_ chart:Trace,_ left:CGFloat,_ right:CGFloat,_ top:CGFloat,_ bottom:CGFloat) throws {
        let compare=chart.windows.count==2
        let gutter:CGFloat=compare ? 58 : 0
        let span=chart.windows.reduce(0.0){$0+$1[1]-$1[0]}
        let unit=(right-left-gutter)/span
        let depth=bottom-top
        func y(_ p:Double)->CGFloat {bottom-(p-chart.low)*depth/(chart.high-chart.low)}
        var offset=left
        for (idx,slice) in chart.windows.enumerated() {
            let start=slice[0], stop=slice[1]
            func x(_ t:Double)->CGFloat {offset+(t-start)*unit}
            let end=x(stop)
            let points=chart.rows.filter{$0.t>=start && $0.t<stop}
            // Quiet semitone rules and a time ruler. Both windows share one scale.
            for lev in Int(ceil(chart.low))...Int(floor(chart.high)) {
                let yy=y(Double(lev))
                line(offset,yy,end,yy,1,silver.withAlphaComponent(0.145))
            }
            let major:Double=unit>330 ? 0.5 : unit>100 ? 1 : unit>25 ? 5 : 10
            for mark in 0...Int((stop-start)*10/major) {
                let xx=x(start+Double(mark)*major/10)
                if mark%10 == 0 { line(xx,top,xx,bottom,1,silver.withAlphaComponent(0.146)) }
                let size:CGFloat=(mark%10==0 ? 18 : mark%5==0 ? 12 : 6)
                line(xx,bottom,xx,bottom-size,1.6,silver.withAlphaComponent(0.8))
            }
            line(offset,bottom,end,bottom,1.3,silver.withAlphaComponent(0.38))
            if compare && idx==0 {
                let center=end+gutter*0.5
                for dx:CGFloat in [-6,6] {line(center+dx-6,bottom+9,center+dx+6,bottom-9,2,silver)}
            }
            // A thin segmented reference gives the reviewed note centers, never quantize the contour.
            for n in chart.notes {
                let a=max(start,n[0]),b=min(stop,n[1])
                if a>=b {continue}
                let l=x(a),r=x(b)
                let cy=y(n[2])
                line(l,cy,r,cy,1.7,silver.withAlphaComponent(0.56))
                if r-l>=108 {
                    let t=name(n[2])
                    let anchor=compare ? l+56 : (l+r)/2
                    let zone=points.filter{abs(x($0.t)-anchor)<54}.map{y($0.pitch)}
                    let py=max(top+5,min(cy-(compare ? 86 : 63),(zone.min() ?? cy)-40))
                    let tw=CTLineGetBoundsWithOptions(role(t,"HelveticaNeue-Medium",34,1,cream),[.useGlyphPathBounds]).width
                    try type(t,"HelveticaNeue-Medium",34,anchor-tw/2,py,cream,1)
                }
            }
            // Lines beneath F0 are a tapered fill. Their evenly spaced positions carry no measurements.
            var groups:[[Sample]]=[]
            for p in points {
                if let prev=groups.last?.last,p.t-prev.t<0.008 {
                    groups[groups.count-1].append(p)
                } else {groups.append([p])}
            }
            ctx.saveGState()
            ctx.clip(to:CGRect(x:offset-8,y:h-bottom,width:end-offset+16,height:depth+30))
            ctx.setLineCap(.round)
            ctx.setLineJoin(.round)
            for group in groups where group.count>1 {
                func curve(_ fraction:CGFloat)->CGMutablePath {
                    let path=CGMutablePath()
                    for (j,p) in group.enumerated() {
                        let py=y(p.pitch)
                        let location=CGPoint(x:x(p.t), y:h-py-(bottom-5-py)*fraction)
                        if j==0 {path.move(to:location)} else {path.addLine(to:location)}
                    }
                    return path
                }
                let main=curve(0)
                for i in (1...23).reversed() {
                    let k=CGFloat(i)/24
                    ctx.setStrokeColor(gold.withAlphaComponent(0.66*pow(1-k,2.1)).cgColor)
                    ctx.setLineWidth(1.45)
                    ctx.addPath(curve(k))
                    ctx.strokePath()
                }
                for (size,opacity):(CGFloat,CGFloat) in [(36,0.025),(21,0.055),(12,0.095),(6,0.95),(2,1)] {
                    ctx.setLineWidth(size)
                    ctx.setStrokeColor((size==2 ? cream : gold).withAlphaComponent(opacity).cgColor)
                    ctx.addPath(main)
                    ctx.strokePath()
                }
            }
            ctx.restoreGState()
            let time=issue.cues[idx]
            let ts=String(format:"%02d:%04.1f",Int(time)/60,time.truncatingRemainder(dividingBy:60))
            let cueX=x(max(start,time))
            try type(ts,"Menlo",26,max(offset,min(cueX-50,end-120)),bottom+47,silver)
            if compare || issue.mode=="single" {
                line(cueX,bottom+3,cueX,bottom-26,3,gold)
            }
            if !compare && issue.cues.count==2 {
                let mark=issue.cues[1]
                let when=String(format:"%02d:%04.1f",Int(mark)/60,mark.truncatingRemainder(dividingBy:60))
                let ax=x(max(mark,start))
                try type(when,"Menlo",26,min(end,max(offset+280,ax+53)),bottom+47,gold,0,right:true)
                if let p=points.min(by:{abs($0.t-mark)<abs($1.t-mark)}),abs(p.t-mark)<0.004 {
                    let py=y(p.pitch)
                    line(ax,bottom,ax,py,1.8,gold.withAlphaComponent(0.72))
                    ctx.saveGState()
                    ctx.translateBy(x:ax,y:h-py)
                    ctx.rotate(by:CGFloat.pi/4)
                    ctx.setFillColor(cream.cgColor)
                    ctx.fill(CGRect(x:-8,y:-8,width:16,height:16))
                    ctx.restoreGState()
                }
            }
            offset=end+gutter
        }
    }
    func draw(_ trace:Trace) throws -> Data {
        guard let bmp=NSBitmapImageRep(bitmapDataPlanes:nil,pixelsWide:shape.w,pixelsHigh:shape.h,
            bitsPerSample:8,samplesPerPixel:4,hasAlpha:true,isPlanar:false,colorSpaceName:.deviceRGB,
            bytesPerRow:0,bitsPerPixel:0), let canvas=NSGraphicsContext(bitmapImageRep:bmp)
            else {throw Invalid("Cannot open a graphic context.")}
        NSGraphicsContext.saveGraphicsState()
        NSGraphicsContext.current=canvas
        defer { NSGraphicsContext.restoreGraphicsState() }
        ctx.setFillColor(ink.cgColor)
        ctx.fill(CGRect(x:0,y:0,width:w,height:h))
        try header()
        let x:CGFloat=wide ? 94 : 72
        let maxTitle:CGFloat=wide ? 770 : w-2*x
        let titleY:CGFloat=wide ? 425 : square ? 238 : 324
        let artistY:CGFloat=wide ? 565 : square ? 353 : 467
        let titleSize:CGFloat=cn ? (wide ? 124 : square ? 121 : 143) : (wide ? 91 : square ? 99 : 108)
        try type(c.song,cn ? "STSongti-SC-Bold" : "Baskerville",titleSize,x,titleY,cream,cn ? 5 : -1,width:maxTitle)
        try type(c.artist,cn ? "PingFangSC-Medium" : "HelveticaNeue-Medium",wide ? 39 : square ? 35 : 42,x+4,artistY,gold,cn ? 6 : 2,width:maxTitle)
        let gx:CGFloat=wide ? 938 : x
        try chart(trace,gx,w-x,wide ? 310 : square ? 447 : 615,wide ? 743 : square ? 798 : 1065)
        let footY:CGFloat=wide ? 934 : square ? 973 : 1298
        try type(c.focus,cn ? "PingFangSC-Medium" : "Baskerville",cn ? 47 : 54,x,footY,cream,cn ? 1 : 0,width:(wide ? 1040 : 670))
        try type(c.category,"Menlo",26,w-x,footY,silver,3,width:244,right:true)
        guard let output=bmp.representation(using:.jpeg,properties:[.compressionFactor:0.97])
            else {throw Invalid("Failed to encode JPEG.")}
        return output
    }
}

func main() throws {
    let args=CommandLine.arguments
    let usage = "Usage: series manifest.json output-directory [--shape wide|square|portrait|all]"
    try require(args.count == 3 || (args.count == 5 && args[3] == "--shape"), usage)
    let shapes: [Shape]
    switch args.count == 5 ? args[4] : "all" {
    case "wide": shapes = [.wide]
    case "square": shapes = [.square]
    case "portrait": shapes = [.portrait]
    case "all": shapes = Shape.allCases
    default: throw Invalid(usage)
    }
    let sheet=URL(fileURLWithPath:args[1]).standardizedFileURL
    let input=try Data(contentsOf:sheet)
    let issue:Issue
    do { issue=try JSONDecoder().decode(Issue.self,from:input) }
    catch DecodingError.keyNotFound(let key,_) {
        throw Invalid("Missing field "+key.stringValue+". For older issues, replace art with trace, slices and notes. Use focus instead of headline.")
    }
    try require(issue.zh != nil || issue.en != nil,"Include at least one language.")
    try require(issue.episode.range(of:"^[0-9]{3}$",options:.regularExpression) != nil,"Use a three-digit episode number.")
    try require(["compare","follow","single"].contains(issue.mode) && issue.cues.count==(issue.mode=="single" ? 1 : 2),
                "A comparison or sequence takes two cues. A single event takes one.")
    try require(issue.cues.allSatisfy{$0>=0 && $0<issue.duration && abs(($0*10).rounded()-$0*10)<0.0001} &&
                (issue.cues.count==1 || issue.cues[0]<issue.cues[1]),"Use increasing edit seconds to tenths within the video.")
    let dest=URL(fileURLWithPath:args[2],isDirectory:true).appendingPathComponent(issue.episode)
    try require(!fm.fileExists(atPath:dest.path),"This episode exists. Choose a fresh revision directory.")
    let trace = try Trace(issue,sheet)
    var files:[String:Data]=[:]
    var movies:[String:URL]=[:]
    func expand(_ value:String) throws -> String {
        var result=value
        for (index,sec) in issue.cues.enumerated() {
            result=result.replacingOccurrences(of:"{{"+String(index+1)+"}}",with:String(format:"%.1f",sec))
        }
        try require(!result.contains("{{") && !result.contains("}}"),"Check replay cue references.")
        return result
    }
    for (language,copy) in [("ZH",issue.zh),("EN",issue.en)] {
        guard let c=copy else {continue}
        try validate(c)
        if let path=c.movie {
            let film=URL(fileURLWithPath:path,relativeTo:sheet.deletingLastPathComponent()).standardizedFileURL
            try require(film.pathExtension.lowercased()=="mp4" && fm.isReadableFile(atPath:film.path),
                        "Supply an approved local MP4 or omit the movie key.")
            let probe=Process(),pipe=Pipe()
            probe.executableURL=URL(fileURLWithPath:"/usr/bin/env")
            probe.arguments=["ffprobe","-v","error","-protocol_whitelist","file,pipe","-select_streams","v:0","-show_entries",
                             "stream=duration","-of","csv=p=0",film.path]
            probe.standardOutput=pipe
            try probe.run()
            let data=pipe.fileHandleForReading.readDataToEndOfFile()
            probe.waitUntilExit()
            let seconds=Double(String(decoding:data,as:UTF8.self).trimmingCharacters(in:.whitespacesAndNewlines)) ?? -1
            try require(probe.terminationStatus==0 && abs(seconds-issue.duration)<0.041 && issue.cues.allSatisfy{$0<seconds},
                        "Video length or replay marks do not match this cut.")
            movies[language+"/Vocal-Scope-"+issue.episode+"-"+language+".mp4"]=film
        }
        let cn=language=="ZH"
        for shape in shapes {
            let grid=Layout(shape:shape,issue:issue,cn:cn,c:c)
            files[language+"/cover-"+shape.rawValue+".jpg"]=try grid.draw(trace)
        }
        let tags=c.tags.map{"#"+$0}.joined(separator:" ")
        let credit="DRIFTER · VOCAL SCOPE "+issue.episode
        let body=c.paragraphs.joined(separator:"\n\n")+"\n\n"+credit+"\n\n"+tags
        let post=c.title+"\n\n"+body+"\n"
        let note=(cn ? "建议首评" : "Suggested first comment")+"\n"+c.comment+"\n\n" +
            (cn ? "图片描述" : "Cover description")+"\n"+c.alt+"\n"
        files[language+"/post.txt"]=Data(try expand(post).utf8)
        files[language+"/extras.txt"]=Data(try expand(note).utf8)
    }
    try fm.createDirectory(at:dest.deletingLastPathComponent(),withIntermediateDirectories:true)
    try fm.createDirectory(at:dest,withIntermediateDirectories:false)
    for (name,content) in files {
        let file=dest.appendingPathComponent(name)
        try fm.createDirectory(at:file.deletingLastPathComponent(),withIntermediateDirectories:true)
        try content.write(to:file,options:.withoutOverwriting)
    }
    for (name,source) in movies {
        try fm.copyItem(at:source,to:dest.appendingPathComponent(name))
    }
    print("Prepared \(files.count+movies.count) local files for episode \(issue.episode).")
}
do {try main()} catch {
    FileHandle.standardError.write(Data((error.localizedDescription+"\n").utf8))
    exit(1)
}
