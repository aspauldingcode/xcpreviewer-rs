// Original integer-grid view composition subset. Not Apple's SwiftUI implementation.
@frozen public struct Pixel {
    public let r: UInt8, g: UInt8, b: UInt8, a: UInt8
    @inlinable public init(_ r: UInt8,_ g: UInt8,_ b: UInt8,_ a: UInt8 = 255) { self.r=r;self.g=g;self.b=b;self.a=a }
    @inlinable public static var clear: Pixel { Pixel(0,0,0,0) }
}
@frozen public struct Rect {
    public let x: Int, y: Int, width: Int, height: Int
    @inlinable public init(_ x: Int,_ y: Int,_ width: Int,_ height: Int) { self.x=x;self.y=y;self.width=width;self.height=height }
    @inlinable public func contains(_ px: Int,_ py: Int) -> Bool { px>=x && py>=y && px<x+width && py<y+height }
}
@frozen public struct Size {
    public let width:Int, height:Int
    @inlinable public init(width:Int,height:Int) {
        precondition(width>=0 && width<=48 && height>=0 && height<=40,"Size outside subset")
        self.width=width;self.height=height
    }
}
public protocol View {
    associatedtype Body: View
    @ViewBuilder var body: Body { get }
    func _pixel(_ x: Int,_ y: Int,in rect: Rect) -> Pixel
    func sizeThatFits(_ proposal:Size)->Size
}
public enum ColorScheme:UInt32 { case light=0, dark=1 }
public enum EnvironmentKey { case colorScheme }
@usableFromInline nonisolated(unsafe) var _renderColorScheme:ColorScheme = .light
@inlinable public var renderColorScheme:ColorScheme { _renderColorScheme }
@inlinable public func setRenderColorScheme(_ scheme:ColorScheme) { _renderColorScheme=scheme }
@propertyWrapper @frozen public struct Environment {
    public let key:EnvironmentKey
    @inlinable public init(_ key:EnvironmentKey) { self.key=key }
    @inlinable public var wrappedValue:ColorScheme { _renderColorScheme }
}
extension View {
    @inlinable public func _pixel(_ x: Int,_ y: Int,in rect: Rect) -> Pixel { body._pixel(x,y,in:rect) }
    @inlinable public func sizeThatFits(_ proposal:Size)->Size { body.sizeThatFits(proposal) }
    @inlinable public func frame(width: Int,height: Int) -> FixedFrame<Self> { FixedFrame(self,width:width,height:height) }
    @inlinable public func padding(_ amount: Int) -> Padding<Self> { Padding(self,amount) }
    @inlinable public func opacity(_ value: Double) -> Opacity<Self> { Opacity(self,value) }
    @inlinable public func background(_ color:Color)->Background<Self> { Background(self,color) }
    @inlinable public func environment(_ key:EnvironmentKey,_ scheme:ColorScheme)->EnvironmentView<Self> { EnvironmentView(self,key,scheme) }
}
@frozen public struct EnvironmentView<Content:View>: View {
    public typealias Body = Never
    public let content:Content, key:EnvironmentKey, scheme:ColorScheme
    @inlinable public init(_ content:Content,_ key:EnvironmentKey,_ scheme:ColorScheme) { self.content=content;self.key=key;self.scheme=scheme }
    @inlinable public var body:Never { fatalError("Primitive body") }
    @inlinable public func sizeThatFits(_ proposal:Size)->Size {
        let previous=_renderColorScheme;_renderColorScheme=scheme
        defer { _renderColorScheme=previous }
        return content.sizeThatFits(proposal)
    }
    @inlinable public func _pixel(_ x:Int,_ y:Int,in rect:Rect)->Pixel {
        let previous=_renderColorScheme;_renderColorScheme=scheme
        defer { _renderColorScheme=previous }
        return content._pixel(x,y,in:rect)
    }
}
extension Never: View {
    public typealias Body = Never
    @inlinable public var body: Never { self }
    @inlinable public func _pixel(_ x: Int,_ y: Int,in rect: Rect) -> Pixel { switch self {} }
    @inlinable public func sizeThatFits(_ proposal:Size)->Size { switch self {} }
}
@frozen public struct Color: View {
    public typealias Body = Never
    @usableFromInline let storedPixel:Pixel
    @usableFromInline let usesPrimary:Bool
    @inlinable public var pixel:Pixel {
        if usesPrimary { return _renderColorScheme == .dark ? Pixel(255,255,255) : Pixel(0,0,0) }
        return storedPixel
    }
    @inlinable public init(_ pixel: Pixel) { self.storedPixel=pixel;self.usesPrimary=false }
    @usableFromInline init(primary:Bool) { self.storedPixel = .clear;self.usesPrimary=primary }
    @inlinable public var body: Never { fatalError("Primitive body") }
    @inlinable public func _pixel(_ x: Int,_ y: Int,in rect: Rect) -> Pixel { rect.contains(x,y) ? pixel : .clear }
    @inlinable public func sizeThatFits(_ proposal:Size)->Size { proposal }
    @inlinable public static var red: Color { Color(Pixel(255,0,0)) }
    @inlinable public static var green: Color { Color(Pixel(0,255,0)) }
    @inlinable public static var blue: Color { Color(Pixel(0,0,255)) }
    @inlinable public static var clear: Color { Color(.clear) }
    @inlinable public static var black:Color { Color(Pixel(0,0,0)) }
    @inlinable public static var white:Color { Color(Pixel(255,255,255)) }
    @inlinable public static var primary:Color { Color(primary:true) }
}
@frozen public struct EmptyView: View {
    public typealias Body = Never
    @inlinable public init() {}
    @inlinable public var body: Never { fatalError("Primitive body") }
    @inlinable public func _pixel(_ x:Int,_ y:Int,in rect:Rect)->Pixel { .clear }
    @inlinable public func sizeThatFits(_ proposal:Size)->Size { Size(width:0,height:0) }
}
@frozen public struct RoundedRectangle {
    public let cornerRadius:Int
    @inlinable public init(cornerRadius:Int) {
        precondition(cornerRadius>=0 && cornerRadius<=20,"Corner radius outside subset")
        self.cornerRadius=cornerRadius
    }
    @inlinable public func fill(_ color:Color)->RoundedFill { RoundedFill(self,color) }
}
@frozen public struct RoundedFill: View {
    public typealias Body = Never
    public let shape:RoundedRectangle, color:Color
    @inlinable public init(_ shape:RoundedRectangle,_ color:Color) { self.shape=shape;self.color=color }
    @inlinable public var body:Never { fatalError("Primitive body") }
    @inlinable public func sizeThatFits(_ proposal:Size)->Size { proposal }
    @inlinable public func _pixel(_ x:Int,_ y:Int,in rect:Rect)->Pixel {
        guard rect.contains(x,y) else { return .clear }
        let radius=min(shape.cornerRadius,min(rect.width,rect.height)/2)
        let px=(x-rect.x)*2+1, py=(y-rect.y)*2+1, r=radius*2
        let dx=px-min(max(px,r),rect.width*2-r)
        let dy=py-min(max(py,r),rect.height*2-r)
        return dx*dx+dy*dy<=r*r ? color.pixel : .clear
    }
}
@frozen public struct OptionalView<Content:View>: View {
    public typealias Body = Never
    public let content:Content?
    @inlinable public init(_ content:Content?) { self.content=content }
    @inlinable public var body:Never { fatalError("Primitive body") }
    @inlinable public func sizeThatFits(_ proposal:Size)->Size {
        switch content { case .some(let view):return view.sizeThatFits(proposal);case .none:return Size(width:0,height:0) }
    }
    @inlinable public func _pixel(_ x:Int,_ y:Int,in rect:Rect)->Pixel {
        switch content { case .some(let view):return view._pixel(x,y,in:rect);case .none:return .clear }
    }
}
@frozen public struct Overlay<A:View,B:View>: View {
    public typealias Body = Never
    public let bottom:A, top:B
    @inlinable public init(_ bottom:A,_ top:B) { self.bottom=bottom;self.top=top }
    @inlinable public var body:Never { fatalError("Primitive body") }
    @inlinable public func sizeThatFits(_ proposal:Size)->Size {
        let a=bottom.sizeThatFits(proposal),b=top.sizeThatFits(proposal)
        return Size(width:max(a.width,b.width),height:max(a.height,b.height))
    }
    @inlinable public func _pixel(_ x:Int,_ y:Int,in rect:Rect)->Pixel {
        let upper=top._pixel(x,y,in:rect)
        if upper.a==255 { return upper }
        let lower=bottom._pixel(x,y,in:rect)
        if upper.a==0 { return lower }
        let sa=Int(upper.a), da=Int(lower.a), inverse=255-sa
        let denominator=sa*255+da*inverse
        func channel(_ source:UInt8,_ destination:UInt8)->UInt8 {
            UInt8((Int(source)*sa*255+Int(destination)*da*inverse+denominator/2)/denominator)
        }
        return Pixel(channel(upper.r,lower.r),channel(upper.g,lower.g),channel(upper.b,lower.b),UInt8((denominator+127)/255))
    }
}
@frozen public struct Opacity<Content:View>: View {
    public typealias Body = Never
    public let content:Content, factor:UInt8
    @inlinable public init(_ content:Content,_ value:Double) {
        precondition(value.isFinite && value>=0 && value<=1,"Opacity outside subset")
        self.content=content;self.factor=UInt8(value*255+0.5)
    }
    @inlinable public var body:Never { fatalError("Primitive body") }
    @inlinable public func sizeThatFits(_ proposal:Size)->Size { content.sizeThatFits(proposal) }
    @inlinable public func _pixel(_ x:Int,_ y:Int,in rect:Rect)->Pixel {
        let sample=content._pixel(x,y,in:rect)
        let alpha=UInt8((Int(sample.a)*Int(factor)+127)/255)
        return alpha==0 ? .clear : Pixel(sample.r,sample.g,sample.b,alpha)
    }
}
@frozen public enum Either<A:View,B:View>: View {
    public typealias Body = Never
    case first(A), second(B)
    @inlinable public var body:Never { fatalError("Primitive body") }
    @inlinable public func sizeThatFits(_ proposal:Size)->Size {
        switch self { case .first(let a):return a.sizeThatFits(proposal);case .second(let b):return b.sizeThatFits(proposal) }
    }
    @inlinable public func _pixel(_ x:Int,_ y:Int,in rect:Rect)->Pixel {
        switch self { case .first(let a):return a._pixel(x,y,in:rect);case .second(let b):return b._pixel(x,y,in:rect) }
    }
}
@resultBuilder public enum ViewBuilder {
    @inlinable public static func buildBlock()->EmptyView { EmptyView() }
    @inlinable public static func buildOptional<V:View>(_ view:V?)->OptionalView<V> { OptionalView(view) }
    @inlinable public static func buildExpression<V:View>(_ view:V)->V { view }
    @inlinable public static func buildBlock<V:View>(_ view:V)->V { view }
    @inlinable public static func buildBlock<A:View,B:View>(_ a:A,_ b:B)->Overlay<A,B> { Overlay(a,b) }
    @inlinable public static func buildBlock<A:View,B:View,C:View>(_ a:A,_ b:B,_ c:C)->Overlay<Overlay<A,B>,C> { Overlay(Overlay(a,b),c) }
    @inlinable public static func buildEither<A:View,B:View>(first:A)->Either<A,B> { .first(first) }
    @inlinable public static func buildEither<A:View,B:View>(second:B)->Either<A,B> { .second(second) }
}
@frozen public struct ZStack<Content:View>: View {
    public let content:Content
    @inlinable public init(@ViewBuilder content:()->Content) { self.content=content() }
    @inlinable public var body:Content { content }
}
@frozen public struct HStackChildren<A:View,B:View> {
    public let first:A, second:B
    @inlinable public init(_ first:A,_ second:B) { self.first=first;self.second=second }
}
@resultBuilder public enum HStackBuilder {
    @inlinable public static func buildExpression<V:View>(_ view:V)->V { view }
    @inlinable public static func buildBlock<A:View,B:View>(_ a:A,_ b:B)->HStackChildren<A,B> { HStackChildren(a,b) }
}
@frozen public struct AxisStack<A:View,B:View>: View {
    public typealias Body = Never
    public let children:HStackChildren<A,B>, spacing:Int, vertical:Bool
    @inlinable public init(_ children:HStackChildren<A,B>,spacing:Int,vertical:Bool) {
        precondition(spacing>=0 && spacing<=16,"Stack spacing outside subset")
        self.children=children;self.spacing=spacing;self.vertical=vertical
    }
    @inlinable public var body:Never { fatalError("Primitive body") }
    @inlinable public func _major(_ size:Size)->Int { vertical ? size.height : size.width }
    @inlinable public func _cross(_ size:Size)->Int { vertical ? size.width : size.height }
    @inlinable public func _size(_ major:Int,_ cross:Int)->Size {
        vertical ? Size(width:cross,height:major) : Size(width:major,height:cross)
    }
    @inlinable public func _layout(_ proposal:Size)->(Size,Size,Int) {
        let available=max(0,_major(proposal)-spacing),first=available/2,second=available-first
        var a=children.first.sizeThatFits(_size(first,_cross(proposal)))
        var b=children.second.sizeThatFits(_size(second,_cross(proposal)))
        let emptyA=a.width==0 && a.height==0,emptyB=b.width==0 && b.height==0
        var gap=spacing
        if emptyA && emptyB { gap=0 }
        else if emptyA { b=children.second.sizeThatFits(proposal);gap=0 }
        else if emptyB { a=children.first.sizeThatFits(proposal);gap=0 }
        precondition(_major(a)+_major(b)+gap<=_major(proposal),"Stack children exceed major proposal")
        if !emptyA && !emptyB {
            let major=_major(a)+_major(b)+gap,cross=max(_cross(a),_cross(b)),available=major-gap
            let checkA=children.first.sizeThatFits(_size(available/2,cross))
            let checkB=children.second.sizeThatFits(_size(available-available/2,cross))
            precondition(checkA.width==a.width && checkA.height==a.height && checkB.width==b.width && checkB.height==b.height,"Stack unstable equal-offer layout outside subset")
        }
        return (a,b,gap)
    }
    @inlinable public func sizeThatFits(_ proposal:Size)->Size {
        let (a,b,gap)=_layout(proposal)
        return _size(_major(a)+_major(b)+gap,max(_cross(a),_cross(b)))
    }
    @inlinable public func _pixel(_ x:Int,_ y:Int,in rect:Rect)->Pixel {
        let (a,b,gap)=_layout(Size(width:rect.width,height:rect.height))
        let size=_size(_major(a)+_major(b)+gap,max(_cross(a),_cross(b)))
        let left=rect.x+(rect.width-size.width)/2,top=rect.y+(rect.height-size.height)/2
        let first=vertical ? Rect(left+(size.width-a.width)/2,top,a.width,a.height) : Rect(left,top+(size.height-a.height)/2,a.width,a.height)
        let second=vertical ? Rect(left+(size.width-b.width)/2,top+a.height+gap,b.width,b.height) : Rect(left+a.width+gap,top+(size.height-b.height)/2,b.width,b.height)
        if first.contains(x,y) { return children.first._pixel(x,y,in:first) }
        if second.contains(x,y) { return children.second._pixel(x,y,in:second) }
        return .clear
    }
}
@frozen public struct HStack<A:View,B:View>: View {
    public let children:HStackChildren<A,B>, spacing:Int
    @inlinable public init(spacing:Int=0,@HStackBuilder content:()->HStackChildren<A,B>) {
        precondition(spacing>=0 && spacing<=16,"HStack spacing outside subset")
        self.spacing=spacing;self.children=content()
    }
    @inlinable public var body:AxisStack<A,B> { AxisStack(children,spacing:spacing,vertical:false) }
    @inlinable public func _layout(_ proposal:Size)->(Size,Size,Int) { body._layout(proposal) }
}
@frozen public struct VStack<A:View,B:View>: View {
    public let children:HStackChildren<A,B>, spacing:Int
    @inlinable public init(spacing:Int=0,@HStackBuilder content:()->HStackChildren<A,B>) {
        precondition(spacing>=0 && spacing<=16,"VStack spacing outside subset")
        self.spacing=spacing;self.children=content()
    }
    @inlinable public var body:AxisStack<A,B> { AxisStack(children,spacing:spacing,vertical:true) }
}
@frozen public struct FixedFrame<Content:View>: View {
    public typealias Body = Never
    public let content:Content, width:Int, height:Int
    @inlinable public init(_ content:Content,width:Int,height:Int) {
        precondition(width>0 && width<=48 && height>0 && height<=40,"Fixed frame outside subset")
        self.content=content;self.width=width;self.height=height
    }
    @inlinable public var body:Never { fatalError("Primitive body") }
    @inlinable public func sizeThatFits(_ proposal:Size)->Size { Size(width:width,height:height) }
    @inlinable public func _pixel(_ x:Int,_ y:Int,in rect:Rect)->Pixel {
        let inner=Rect(rect.x+(rect.width-width)/2,rect.y+(rect.height-height)/2,width,height)
        return inner.contains(x,y) ? content._pixel(x,y,in:inner) : .clear
    }
}
@frozen public struct Padding<Content:View>: View {
    public typealias Body = Never
    public let content:Content, amount:Int
    @inlinable public init(_ content:Content,_ amount:Int) { precondition(amount>=0 && amount<=16,"Padding outside subset");self.content=content;self.amount=amount }
    @inlinable public var body:Never { fatalError("Primitive body") }
    @inlinable public func sizeThatFits(_ proposal:Size)->Size {
        let inner=Size(width:max(0,proposal.width-amount*2),height:max(0,proposal.height-amount*2))
        let child=content.sizeThatFits(inner)
        return Size(width:child.width+amount*2,height:child.height+amount*2)
    }
    @inlinable public func _pixel(_ x:Int,_ y:Int,in rect:Rect)->Pixel {
        let inner=Rect(rect.x+amount,rect.y+amount,max(0,rect.width-amount*2),max(0,rect.height-amount*2))
        return inner.contains(x,y) ? content._pixel(x,y,in:inner) : .clear
    }
}
@frozen public struct Background<Content:View>: View {
    public typealias Body = Never
    public let content:Content, color:Color
    @inlinable public init(_ content:Content,_ color:Color) { self.content=content;self.color=color }
    @inlinable public var body:Never { fatalError("Primitive body") }
    @inlinable public func sizeThatFits(_ proposal:Size)->Size { content.sizeThatFits(proposal) }
    @inlinable public func _pixel(_ x:Int,_ y:Int,in rect:Rect)->Pixel {
        let size=content.sizeThatFits(Size(width:rect.width,height:rect.height))
        let bounds=Rect(rect.x+(rect.width-size.width)/2,rect.y+(rect.height-size.height)/2,size.width,size.height)
        return bounds.contains(x,y) ? Overlay(color,content)._pixel(x,y,in:bounds) : .clear
    }
}
