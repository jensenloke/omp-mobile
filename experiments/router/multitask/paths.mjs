import {paths,ctx} from '../policy/paths.mjs'
import {decide as cap} from '../capability/cap.mjs'
import {decide} from './model.mjs'
export const all={...paths,cap:q=>cap(q,ctx),joint:q=>decide(q,ctx),filtered:q=>decide(q,ctx,true)}
