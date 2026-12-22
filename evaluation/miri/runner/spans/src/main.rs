use std::io::Read;
use syn::{Expr,Token,visit::{self, Visit},spanned::Spanned,punctuated::Punctuated};
use quote::ToTokens;
use serde_json::{Value,json};

fn pos(e:&impl Spanned)->[usize;2] {
    let range=e.span().byte_range();
    [range.start,range.end]
}
#[derive(Default)]
struct Finder {
    root:Option<[usize;2]>,
    found:Vec<Value>,
    owner:String,
    nesting:usize,
}
impl Finder{
    fn record(&mut self,e:&Expr,op:&str,ops:Vec<&Expr>){
        self.found.push(json!({"op":op,"expr":pos(e),"root":self.root.unwrap_or_else(||pos(e)),
            "args":ops.iter().map(|x|pos(*x)).collect::<Vec<_>>(),"owner":self.owner}));
    }
}
impl<'a> Visit<'a> for Finder{
    fn visit_item_fn(&mut self,item:&'a syn::ItemFn) {
        let saved=std::mem::replace(&mut self.owner,item.sig.ident.to_string());
        let old=self.root.take();
        if item.sig.constness.is_none(){visit::visit_block(self,&item.block);}
        self.root=old;self.owner=saved;
    }
    fn visit_item_const(&mut self,_:&'a syn::ItemConst){}
    fn visit_item_static(&mut self,_:&'a syn::ItemStatic){}
    fn visit_type(&mut self,_:&'a syn::Type){}
    fn visit_expr_const(&mut self,_:&'a syn::ExprConst){}
    fn visit_macro(&mut self,m:&'a syn::Macro) {
        let id=m.path.segments.last().unwrap().ident.to_string();
        let accepted=["assert_eq","debug_assert_eq","assert_ne","debug_assert_ne","assert","debug_assert","dbg","print","println","eprintln","black_box"];
        if !accepted.contains(&id.as_str()) || self.nesting>=24 {return;}
        if let Ok(xs)=m.parse_body_with(Punctuated::<Expr,Token![,]>::parse_terminated){
            let old=self.root.take();
            self.nesting+=1;
            for arg in xs.iter().take(if id.contains("assert"){2}else{usize::MAX}) {self.visit_expr(arg);}
            self.nesting-=1;
            self.root=old;
        }
    }
    fn visit_expr(&mut self,e:&'a Expr){
        let old=self.root;
        let mut inherit=false;
        match e {
            Expr::Binary(b)=>{
                let op=b.op.to_token_stream().to_string();
                if !matches!(op.as_str(),"&&"|"||"|"=="|"!="|"<"|">"|"<="|">="){
                    self.record(e,&op,vec![&b.left,&b.right]);
                    inherit=true;
                }
            }
            Expr::Cast(c)=>{self.record(e,"as",vec![&c.expr]);inherit=true;}
            Expr::Call(c)=>{
                if let Expr::Path(ref p)=*c.func{
                    let name=p.path.segments.last().unwrap().ident.to_string();
                    self.record(e,&name,c.args.iter().collect());
                    inherit=matches!(name.as_str(),"from"|"black_box"|"max"|"min");
                }
            }
            Expr::MethodCall(c)=>{
                let name=c.method.to_string();
                let mut args:Vec<&Expr>=vec![&c.receiver];
                args.extend(c.args.iter());
                self.record(e,&name,args);
                inherit=matches!(name.as_str(),"wrapping_add"|"wrapping_sub"|"wrapping_mul"|"saturating_add"|"saturating_sub"|"abs"|"signum"|"max"|"min"|"round"|"trunc"|"clamp"|"unwrap"|"unwrap_or");
            }
            Expr::Unary(_) | Expr::Paren(_) | Expr::Group(_)=>inherit=true,
            Expr::Const(_)=>return,
            _=>{}
        }
        self.root=if inherit {Some(old.unwrap_or_else(||pos(e)))} else {None};
        visit::visit_expr(self,e);
        self.root=old;
    }
}
fn main(){
    let mut s=String::new();std::io::stdin().read_to_string(&mut s).unwrap();
    let file=syn::parse_file(&s).expect("source must parse");
    let mut finder=Finder::default();
    finder.visit_file(&file);
    println!("{}",Value::Array(finder.found));
}
