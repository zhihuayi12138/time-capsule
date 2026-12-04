import { Want } from '@kit.AbilityKit';

/**
 * 深链：把「外部入口」落到具体胶囊上。
 *
 * 两个来源要区分清楚：
 * 1. 系统提醒的 wantAgent.uri = timecapsule://detail/<胶囊 id>
 *    应用被杀掉时由 onCreate 收到，应用在跑时由 onNewWant 收到。
 * 2. 桌面卡片的 postCardAction，parameters.capsuleId 里带着卡片上展示的那条胶囊。
 *
 * Ability 侧只负责把 id 存下来，具体怎么跳由页面决定 ——
 * Ability 里拿不到 NavPathStack，硬跳会导致页面栈与实际显示不一致。
 */
export class DeepLink {
  /** AppStorage 里的键：值每变一次，根页面就重新读一次 pendingId */
  static readonly KEY_SEQ: string = 'deepLinkSeq';

  private static pendingId: string = '';
  private static seq: number = 0;

  /**
   * 从 Want 里解析出胶囊 id。
   * 解析不出来就返回空串 —— 打开首页是安全的默认行为，不要因此报错。
   */
  static parse(want: Want): string {
    const uri: string = want.uri === undefined ? '' : want.uri;
    const prefix: string = 'timecapsule://detail/';
    if (uri.length > prefix.length && uri.indexOf(prefix) === 0) {
      return uri.substring(prefix.length);
    }
    const params: Record<string, Object> | undefined = want.parameters;
    if (params !== undefined) {
      const raw: Object | undefined = params['capsuleId'];
      if (raw !== undefined) {
        const id: string = `${raw}`;
        if (id.length > 0) {
          return id;
        }
      }
    }
    return '';
  }

  /** Ability 收到 Want 时调用；解析不到就什么都不做 */
  static capture(want: Want): void {
    const id: string = DeepLink.parse(want);
    if (id.length === 0) {
      return;
    }
    DeepLink.pendingId = id;
    DeepLink.seq = DeepLink.seq + 1;
    AppStorage.setOrCreate<number>(DeepLink.KEY_SEQ, DeepLink.seq);
  }

  /** 页面取走一次性待跳转目标，取完即清，避免返回首页时又被弹进详情 */
  static take(): string {
    const id: string = DeepLink.pendingId;
    DeepLink.pendingId = '';
    return id;
  }

  static hasPending(): boolean {
    return DeepLink.pendingId.length > 0;
  }
}
