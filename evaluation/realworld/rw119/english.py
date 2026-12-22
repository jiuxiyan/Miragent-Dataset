"""Pinned English views. Each digest binds the masked upstream bytes to the English bytes.

The value is mark([sha(masked), sha(english)]). Every other file must equal the
masked upstream source byte for byte. Localized lines keep their original numbers.
"""

PAIRS = {
    ('R-028', 'src/elapsed_time.rs'):
        '04024eae89aaafae7420534419938b801110930f6a0b5e47d3bed7d1ceb78a9e',
    ('R-028', 'src/fast_thread_pool/const_num.rs'):
        'c8f5460c37766b9976d293cdf7ecaf9180dca50854f2bc64be7831b5597949e4',
    ('R-028', 'src/fast_thread_pool/lite.rs'):
        '6434a9f1cf67bb11265a84ab6b3655258b688f4a1fdf3bd787dd6475a3e1ae51',
    ('R-028', 'src/fast_thread_pool/mod.rs'):
        '3eaf7c67d414b85d3c30f6577cabf26bd0c8f9b4fa6b7b7ddf3398eb40324526',
    ('R-028', 'src/fast_thread_pool/pool.rs'):
        '3f5c7c0bb6c4880a361dda27990151328ee8ac4e037774e6363790c9b0a12c97',
    ('R-028', 'src/fast_thread_pool/task_executor.rs'):
        'fb98de9f85ed516cbb6fe6b6bdc201837ce72be4e4e52acb3117fe9a056d81e3',
    ('R-028', 'src/fast_thread_pool/task_executor_crossbeam.rs'):
        '5a591541761cfeac16584d9092f54d68c554addca21b4bd699736b48379e2eb3',
    ('R-028', 'src/fast_thread_pool/task_executor_new2.rs'):
        '242e6fc892a9cdfa674f2fb960c1f277766e6023773da8e70557a546f773402a',
    ('R-028', 'src/fast_thread_pool/task_executor_std.rs'):
        '9e846a21d3144f618dcab325550762131b6911e9c710a37a89dee0b3bf44a4c7',
    ('R-028', 'src/fast_thread_pool/task_executor_thingbuf.rs'):
        '1edd48b65d5ca3467ea69704dc9d1b891decbd8588be09c57d6a8aeeea419b22',
    ('R-028', 'src/static_type.rs'):
        'f4869315302bdee1a225b383538fb45b5c0e521ed752954c33fef25c7050463c',
    ('R-028', 'src/stock_pool.rs'):
        '5bc5cff4f48ab2483243995720263fc24aef5c27a9d8abf13055811909ca6a09',
    ('R-028', 'src/unsafe_cell_type.rs'):
        '0b8f73ffef7c338ed82b98efd8d6c54bd0c68b5b1421d591eb22f526c900830e',
    ('R-037', 'src/bytes_helper.rs'):
        'e5477708772a6ec48096c4488ec48c31d55b043e929dab7473f95dffba1d0283',
    ('R-037', 'src/file/day/fq.rs'):
        'a7c9dfe49340d7fbf563b02f4e9a753f70e2ae31109641dd3e79044ae638cd11',
    ('R-037', 'src/file/day/mod.rs'):
        'eadbbde7f05ece4fefed943d066b30096252e0ec81e9c9919a8afd089dcdfec8',
    ('R-037', 'src/file/gbbq/fq.rs'):
        '53e07beb4d602cacccbcf041acf0e6c95528c3de8274cf96177edf1911e6e4d6',
    ('R-037', 'src/file/gbbq/mod.rs'):
        'f37184566293ed0b3906d0fb17d49b502eff6c7980bb6983f54385557f6c5658',
    ('R-037', 'src/file/lc/mod.rs'):
        'ec3871101afe40e80ef438c02397dc2183c007ce965e21348ce1a6dedfbb5615',
    ('R-037', 'src/tcp/basic.rs'):
        '2cd9d2b9597a3842933c2f6f107249990baa23919364750c70d675d491d0354a',
    ('R-037', 'src/tcp/helper.rs'):
        'b96df607ca224fc8b3d836a4a05b39f0cde05a82edd4f09f2df31d69cf44956a',
    ('R-037', 'src/tcp/ip.rs'):
        '9efc40f7d2d02de21b21562e567ff54c18077c99493c199dee084deecd7b33c1',
    ('R-037', 'src/tcp/mod.rs'):
        '5b594a6e9a164120327dc5e86ed6300e2d82684f0fbcad8210bd4809d633eb48',
    ('R-037', 'src/tcp/stock/kline.rs'):
        '84c0dc3f2666bab054aeb7733fb6d788687d1feb00f11c0679ba0eb8380d13c2',
    ('R-037', 'src/tcp/stock/xdxr.rs'):
        'b31e68d645a3b9860cd7c9516e92e56ea35e1ee8ecbd35c133a786f4061c519b',
}


# Two local variable names occur on these six lines, including both declarations.
POOL_VIEW = '553aecd40caae503035481513c57191756d89136460f254fa7ac873638cedc6d'
POOL_LINES = (116, 130, 141, 158, 184, 185)
