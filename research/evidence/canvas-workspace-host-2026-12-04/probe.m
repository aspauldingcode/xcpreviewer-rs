#import <Foundation/Foundation.h>
#import <objc/runtime.h>
#import <objc/message.h>
#include <dlfcn.h>
#include <unistd.h>
#include <string.h>
extern unsigned owned_image_count(void);
extern const char *owned_image_path(unsigned);
extern const unsigned char *owned_image_uuid(unsigned);
extern uintptr_t owned_symbol_offset(void *);
extern const char *owned_symbol_path(void *);
static void emit(NSDictionary *row) {
 NSData *data=[NSJSONSerialization dataWithJSONObject:row options:NSJSONWritingSortedKeys error:nil];
 write(1,data.bytes,data.length);write(1,"\n",1);
}
static void checkImage(const char *path,const char *expected) {
 unsigned found=0;
 for(unsigned i=0;i<owned_image_count();i++) if(strcmp(owned_image_path(i),path)==0) {
  const unsigned char *b=owned_image_uuid(i);char uuid[33];for(int k=0;k<16;k++)sprintf(uuid+2*k,"%02x",b[k]);
  if(strcmp(uuid,expected))abort();found++;
 }
 if(found!=1)abort();
}
static void checkMethod(Class c,SEL selector,const char *encoding,const char *image,uintptr_t offset) {
 Method m=class_getClassMethod(c,selector);if(!m||strcmp(method_getTypeEncoding(m),encoding))abort();
 void *fn=(void*)method_getImplementation(m);
 if(strcmp(owned_symbol_path(fn),image)||owned_symbol_offset(fn)!=offset)abort();
}
int main(int argc,char **argv) { @autoreleasepool {
 if(argc!=2)return 64;
 const char *plugin="/Applications/Xcode.app/Contents/PlugIns/PreviewsXcode.framework/Versions/A/PreviewsXcode";
 const char *ide="/Applications/Xcode.app/Contents/Frameworks/IDEFoundation.framework/Versions/A/IDEFoundation";
 const char *dvt="/Applications/Xcode.app/Contents/SharedFrameworks/DVTFoundation.framework/Versions/A/DVTFoundation";
 if(!dlopen(plugin,RTLD_NOW|RTLD_LOCAL))return 70;
 checkImage(plugin,"84a49c7605703f08b98c9663629d162e");
 checkImage(ide,"f1e19893270b36108bc2b35130d7804e");checkImage(dvt,"d38e34e7c9d2349087ee08ac154586a1");
 Class pathClass=objc_getClass("DVTFilePath"),typeClass=objc_getClass("DVTFileDataType"),workspaceClass=objc_getClass("IDEWorkspace");
 SEL pathSEL=sel_registerName("filePathForPathString:"),typeSEL=sel_registerName("fileDataTypeForFilePath:error:"),workspaceSEL=sel_registerName("retainedContainerAtFilePath:fileDataType:workspace:error:");
 checkMethod(pathClass,pathSEL,"@24@0:8@16",dvt,0xa1314);
 checkMethod(typeClass,typeSEL,"@32@0:8@16^@24",dvt,0xb3910);
 checkMethod(workspaceClass,workspaceSEL,"@48@0:8@16@24@32^@40",ide,0x1f9cd0);
 emit(@{@"event":@"qualified"});
 NSString *input=[NSString stringWithUTF8String:argv[1]];
 id path=((id(*)(id,SEL,id))objc_msgSend)(pathClass,pathSEL,input);
 if(!path){emit(@{@"event":@"path-nil"});return 71;}
 emit(@{@"event":@"path-created"});
 NSError *error=nil;
 id type=((id(*)(id,SEL,id,NSError**))objc_msgSend)(typeClass,typeSEL,path,&error);
 if(!type){emit(@{@"event":@"type-nil",@"error":error.description?:@"none"});return 72;}
 emit(@{@"event":@"type-created",@"class":NSStringFromClass([type class])});
 error=nil;
 id workspace=((id(*)(id,SEL,id,id,id,NSError**))objc_msgSend)(workspaceClass,workspaceSEL,path,type,nil,&error);
 if(!workspace){emit(@{@"event":@"workspace-nil",@"error":error.description?:@"none"});return 73;}
 BOOL expected=[workspace isKindOfClass:workspaceClass];
 emit(@{@"event":@"workspace-returned",@"class":NSStringFromClass([workspace class]),@"expected_class":@(expected)});
 [workspace release];emit(@{@"event":@"owned-retain-released",@"reclamation_verified":@NO});
 return expected?0:74;
}}
