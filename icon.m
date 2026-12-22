#import <Cocoa/Cocoa.h>
NSColor *color(int hex){return [NSColor colorWithSRGBRed:((hex>>16)&255)/255.0 green:((hex>>8)&255)/255.0 blue:(hex&255)/255.0 alpha:1];}
NSBezierPath *box(CGFloat x,CGFloat y,CGFloat w,CGFloat h,CGFloat r){return [NSBezierPath bezierPathWithRoundedRect:NSMakeRect(x,y,w,h) xRadius:r yRadius:r];}
void fill(NSBezierPath *p,int hex){[color(hex) setFill];[p fill];}
void grad(NSBezierPath *p,int a,int b){[[[NSGradient alloc]initWithStartingColor:color(a) endingColor:color(b)] drawInBezierPath:p angle:-65];}
int main(int argc,char **argv){@autoreleasepool{
for(int s=16;s<=512;s*=2){
 if(s==64)continue;
 for(int k=1;k<=2;k++){
 int n=s*k;
 NSBitmapImageRep *bmp=[[NSBitmapImageRep alloc]initWithBitmapDataPlanes:NULL pixelsWide:n pixelsHigh:n bitsPerSample:8 samplesPerPixel:4 hasAlpha:YES isPlanar:NO colorSpaceName:NSDeviceRGBColorSpace bytesPerRow:0 bitsPerPixel:0];
 [NSGraphicsContext saveGraphicsState];
 [NSGraphicsContext setCurrentContext:[NSGraphicsContext graphicsContextWithBitmapImageRep:bmp]];
 NSAffineTransform *t=[NSAffineTransform transform];[t scaleBy:n/1024.0];[t concat];
 NSBezierPath *bg=box(80,80,864,864,198);
 [NSGraphicsContext saveGraphicsState];
 NSShadow *sh=[NSShadow new];sh.shadowBlurRadius=22;sh.shadowOffset=NSMakeSize(0,-12);sh.shadowColor=[NSColor colorWithWhite:0 alpha:.28];[sh set];fill(bg,0x103660);
 [NSGraphicsContext restoreGraphicsState];
 grad(bg,0x2374a7,0x101337);
 grad(box(91,92,842,839,188),0x134b86,0x121432);
 NSBezierPath *bubble=box(213,309,596,431,122);
 NSBezierPath *tail=[NSBezierPath bezierPath];[tail moveToPoint:NSMakePoint(325,344)];[tail lineToPoint:NSMakePoint(325,223)];[tail curveToPoint:NSMakePoint(351,212) controlPoint1:NSMakePoint(325,209) controlPoint2:NSMakePoint(339,202)];[tail lineToPoint:NSMakePoint(475,330)];[tail closePath];
 fill(tail,0xc3f6f9);grad(bubble,0xffffff,0xc3f6f9);
 int h[]={86,180,278,142,224,108};
 for(int j=0;j<6;j++){fill(box(297+j*76,526-h[j]/2,46,h[j],23),0x104878);}
 fill(box(617,177,260,260,130),0x101c42);
 grad(box(641,201,212,212,106),0xff8465,0xfa254d);
 [NSGraphicsContext restoreGraphicsState];
 NSString *path=[NSString stringWithFormat:@"%s/icon_%dx%d%@.png",argv[1],s,s,k==2?@"@2x":@""];
 [[bmp representationUsingType:NSBitmapImageFileTypePNG properties:@{}]writeToFile:path atomically:YES];
 }
}
}return 0;}
