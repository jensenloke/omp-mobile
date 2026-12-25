import {all as existing} from '../abstain/paths.mjs'
import {ctx} from '../policy/paths.mjs'
import {decide} from './model.mjs'
import {decide as control} from './control.mjs'
export const all={...existing,control:q=>control(q,ctx,.9),fixed:q=>control(q,ctx,.994),tuned:q=>decide(q,ctx,.90),tight:q=>decide(q,ctx,.994)}
