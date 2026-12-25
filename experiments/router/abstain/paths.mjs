import {all as existing} from '../multitask/paths.mjs'
import {ctx} from '../policy/paths.mjs'
import {decide} from './model.mjs'
export const all={...existing,six:q=>decide(q,ctx,0),at90:q=>decide(q,ctx,.9),learned:q=>decide(q,ctx)}
