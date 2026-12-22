#[test] fn repaired_entry_completes(){main();}
#[test] fn points_to_target_and_preserves_it(){
    for value in [0u32,1,42,u32::MAX]{let dummy=9;let mut r=&dummy;let mut target=value;retarget(&mut r,&mut target);
        assert_eq!(*r,value);assert_eq!(r as *const u32,&target as *const u32);assert_eq!(target,value);}
}
#[test] fn each_call_tracks_its_own_target(){let d=0;let(mut a,mut b)=(3,7);let mut r=&d;retarget(&mut r,&mut a);assert_eq!(*r,3);retarget(&mut r,&mut b);assert_eq!(*r,7);}
