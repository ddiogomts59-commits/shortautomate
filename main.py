"""CLI principal do sistema de automação de clips Twitch -> Shorts/Reels."""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import shutil
import time
from datetime import datetime
from pathlib import Path

from src.analysis.moment_detector import MomentDetector
from src.config_loader import AppConfig, load_config
from src.content.compliance_checker import ComplianceChecker
from src.content.safe_creator import SafeContentCreator
from src.discovery.finder import BrazilianGamingFinder
from src.monitoring.alerts import send_alert
from src.publishing.scheduler import MultiPlatformScheduler
from src.storage.database import Database
from src.tools.external_tools import ensure_twitch_downloader_cli
from src.twitch.chat_downloader import download_vod_chat
from src.twitch.clip_downloader import create_demo_vod, download_media
from src.twitch.monitor import TwitchMonitor
from src.utils.ffmpeg import resolve_ffmpeg

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("cli")


def run_video_pipeline(
    cfg: AppConfig,
    db: Database,
    video_path: Path,
    streamer: str,
    game: str,
    chat_messages: list[dict] | None = None,
    heatmap: list[dict[str, float]] | None = None,
    platforms: list[str] | None = None,
    dry_run: bool = True,
    vod_id: str = "",
    clip_id: str = "",
    source_url: str = "",
    source_platform: str = "twitch",
    enable_ai: bool = True,
) -> dict:
    """Execute detection -> safe creation -> compliance -> multi-platform publish."""
    mon_cfg = cfg.channels.get("monitoring", {})
    ai_cfg = cfg.platforms.get("ai", {})
    detector = MomentDetector(
        min_duration=float(mon_cfg.get("min_clip_duration", 15)),
        max_duration=float(mon_cfg.get("max_clip_duration", 59)),
        target_duration=float(mon_cfg.get("target_duration", 30)),
        whisper_model=str(ai_cfg.get("whisper_model", "base")),
        enable_whisper=enable_ai and bool(ai_cfg.get("whisper_enabled", True)),
    )
    moments = detector.analyze_video(
        video_path=video_path,
        streamer_name=streamer,
        game_name=game,
        chat_messages=chat_messages,
        heatmap=heatmap,
        vod_id=vod_id,
        clip_id=clip_id,
        source_url=source_url,
        source_platform=source_platform,
    )
    if not moments:
        raise RuntimeError("Nenhum momento qualificado detectado.")

    threshold = float(mon_cfg.get("moment_score_threshold", 0.55))
    creator = SafeContentCreator(cfg, enable_ai=enable_ai)
    checker = ComplianceChecker(cfg)
    scheduler = MultiPlatformScheduler(cfg, db)

    processed = []
    # Process top 1 moment in MVP default (or all above threshold)
    candidates = [m for m in moments if m.engagement_score >= threshold] or [moments[0]]

    for idx, moment in enumerate(candidates[:2], start=1):
        moment_id = db.insert_moment(
            vod_id=moment.vod_id,
            clip_id=moment.clip_id,
            source_path=moment.source_path,
            start_timestamp=moment.start_timestamp,
            end_timestamp=moment.end_timestamp,
            duration_seconds=moment.duration_seconds,
            moment_type=moment.moment_type,
            game_name=moment.game_name,
            streamer_name=moment.streamer_name,
            description=moment.description,
            engagement_score=moment.engagement_score,
            chat_velocity_peak=moment.chat_velocity_peak,
            audio_energy_peak=moment.audio_energy_peak,
            visual_action_score=moment.visual_action_score,
            status="processing",
        )

        stem = f"{streamer.lower()}_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{idx}"
        short = creator.create_transformative_short(moment=moment, output_stem=stem)
        comp = checker.validate(short)

        content_id = db.insert_generated_content(
            moment_id=moment_id,
            video_path=str(short.video_path),
            duration_seconds=short.duration_seconds,
            title=short.title,
            description=short.description,
            hashtags=short.hashtags,
            has_original_audio=short.has_original_audio,
            has_voiceover=short.has_voiceover,
            compliance_status=comp.status,
            compliance_notes=comp.summary(),
        )

        pub_results = []
        if comp.is_approved:
            pub_results = scheduler.publish_content(
                content_id=content_id,
                platforms=platforms,
                dry_run=dry_run,
            )
            send_alert(
                cfg,
                title=f"Short gerado ({short.tts_engine_used})",
                message=f"{short.title} -> {len(pub_results)} plataformas processadas (dry_run={dry_run}).",
            )
        else:
            send_alert(
                cfg,
                title="Compliance bloqueou publicação",
                message=f"Content #{content_id}: {comp.summary()}",
                level="warning",
            )

        processed.append(
            {
                "moment_id": moment_id,
                "content_id": content_id,
                "video_path": str(short.video_path),
                "compliance_status": comp.status,
                "compliance_notes": comp.summary(),
                "tts_engine": short.tts_engine_used,
                "publications": [
                    {
                        "platform": r.platform,
                        "success": r.success,
                        "dry_run": r.dry_run,
                        "post_id": r.platform_post_id,
                        "error": r.error_message,
                    }
                    for r in pub_results
                ],
            }
        )

    return {"moments_found": len(moments), "processed": processed}


def cmd_doctor(cfg: AppConfig, db: Database) -> None:
    print("=== Diagnóstico do Ambiente ===")
    try:
        print(f"[OK] FFmpeg: {resolve_ffmpeg()}")
    except Exception as exc:
        print(f"[ERRO] FFmpeg: {exc}")

    for mod in (
        "cv2",
        "edge_tts",
        "pyttsx3",
        "yt_dlp",
        "faster_whisper",
        "chat_downloader",
        "scenedetect",
        "ollama",
        "streamlit",
        "googleapiclient",
    ):
        try:
            __import__(mod)
            print(f"[OK] Pacote Python: {mod}")
        except ImportError:
            print(f"[AVISO] Pacote opcional ausente: {mod}")

    td_cli = ensure_twitch_downloader_cli(cfg.base_dir / "tools", auto_download=False)
    print(f"[{'OK' if td_cli else 'AVISO'}] TwitchDownloaderCLI: {td_cli or 'rode python main.py setup-tools'}")

    try:
        import ollama

        models = [m.model for m in ollama.list().models]
        print(f"[OK] Ollama local ativo. Modelos: {', '.join(models) or 'nenhum'}")
    except Exception as exc:
        print(f"[AVISO] Ollama local indisponível: {exc}")

    monitor = TwitchMonitor(cfg, db)
    scheduler = MultiPlatformScheduler(cfg, db)
    print(f"[INFO] Twitch configurado: {monitor.client.is_configured}")
    for name, pub in scheduler.publishers.items():
        print(f"[INFO] Publisher {name} configurado: {pub.is_configured()}")
    print(f"[INFO] Banco SQLite: {cfg.db_path}")


def cmd_demo(cfg: AppConfig, db: Database, publish_live: bool) -> None:
    demo_vod = cfg.raw_clips_dir / "demo_vod.mp4"
    create_demo_vod(demo_vod, duration_seconds=45)

    # Simulated chat messages peaking around 15s-28s
    chat_msgs = []
    for sec in range(45):
        count = 12 if 15 <= sec <= 28 else 1
        for j in range(count):
            chat_msgs.append(
                {
                    "timestamp": float(sec) + (j * 0.05),
                    "user": f"viewer_{j}",
                    "text": "CLUTCH INSANO KEKW POG" if 15 <= sec <= 28 else "olá chat",
                }
            )

    summary = run_video_pipeline(
        cfg=cfg,
        db=db,
        video_path=demo_vod,
        streamer="Gaules",
        game="Counter-Strike 2",
        chat_messages=chat_msgs,
        dry_run=not publish_live,
        vod_id="demo_vod_001",
        enable_ai=False,
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False))


def main() -> None:
    parser = argparse.ArgumentParser(description="Twitch Clips Automation MVP")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("doctor", help="Verifica dependências e credenciais.")
    sub.add_parser("setup-tools", help="Baixa ferramentas open-source externas (TwitchDownloaderCLI).")

    demo_p = sub.add_parser("demo", help="Executa pipeline completo offline com vídeo demo.")
    demo_p.add_argument("--publish-live", action="store_true", help="Publica de fato usando as APIs configuradas.")

    vid_p = sub.add_parser("process-video", help="Processa um arquivo MP4 local.")
    vid_p.add_argument("--path", required=True, help="Caminho do vídeo MP4.")
    vid_p.add_argument("--streamer", required=True, help="Nome do streamer.")
    vid_p.add_argument("--game", required=True, help="Nome do jogo.")
    vid_p.add_argument("--chat-json", help="JSON opcional com logs de chat [{timestamp, user, text}].")
    vid_p.add_argument("--platforms", nargs="+", help="Lista de plataformas (youtube tiktok instagram facebook).")
    vid_p.add_argument("--publish-live", action="store_true")

    for cmd_name, cmd_help in (
        ("process-url", "Baixa vídeo/clip da Twitch ou YouTube via yt-dlp e processa."),
        ("process-twitch-url", "Alias de process-url para compatibilidade."),
    ):
        url_p = sub.add_parser(cmd_name, help=cmd_help)
        url_p.add_argument("--url", required=True, help="URL da Twitch (clip/VOD) ou YouTube (vídeo/live).")
        url_p.add_argument("--streamer", default="", help="Nome do criador/streamer (auto-detectado no YouTube se omitido).")
        url_p.add_argument("--game", default="Gaming", help="Nome do jogo ou categoria.")
        url_p.add_argument(
            "--section",
            help="Trecho opcional no formato HH:MM:SS-HH:MM:SS (ex: 00:10:00-00:15:00).",
        )
        url_p.add_argument(
            "--max-height",
            type=int,
            default=720,
            help="Resolução máxima do download (padrão: 720p para download rápido).",
        )
        url_p.add_argument(
            "--timeout",
            type=int,
            default=0,
            help="Timeout do download em segundos (0 = sem limite, padrão).",
        )
        url_p.add_argument(
            "--no-chat",
            action="store_true",
            help="Não baixar replay do chat.",
        )
        url_p.add_argument("--platforms", nargs="+")
        url_p.add_argument("--publish-live", action="store_true")

    mon_p = sub.add_parser("monitor", help="Monitora canais configurados na Twitch.")
    mon_p.add_argument("--eventsub", action="store_true", help="Conecta via WebSocket EventSub.")

    pub_p = sub.add_parser("publish", help="Publica um conteúdo já gerado pelo ID.")
    pub_p.add_argument("--content-id", type=int, required=True)
    pub_p.add_argument("--platforms", nargs="+")
    pub_p.add_argument("--publish-live", action="store_true")

    sched_p = sub.add_parser("schedule", help="Agenda Shorts aprovados nos melhores horários escalonados.")
    sched_p.add_argument("--content-id", type=int, help="ID específico do conteúdo.")
    sched_p.add_argument("--all-approved", action="store_true", help="Agenda todos os aprovados ainda na fila.")
    sched_p.add_argument("--platforms", nargs="+")
    sched_p.add_argument("--immediate", action="store_true", help="Agenda para disparo imediato no próximo ciclo do worker.")

    work_p = sub.add_parser("worker", help="Executa a fila de postagens agendadas (e opcionalmente busca automática).")
    work_p.add_argument("--loop", action="store_true", help="Mantém o worker rodando continuamente.")
    work_p.add_argument("--interval", type=int, default=60, help="Intervalo entre verificações em segundos (padrão: 60).")
    work_p.add_argument("--auto-discover", action="store_true", help="Também busca e agenda 1 novo vídeo BR por ciclo.")
    work_p.add_argument("--publish-live", action="store_true", help="Publica de fato usando as APIs configuradas.")

    auth_p = sub.add_parser("auth", help="Gerencia credenciais e autenticação OAuth das plataformas.")
    auth_p.add_argument("action", choices=["status", "init", "youtube", "facebook", "tiktok"], help="status | init | youtube | facebook | tiktok")
    auth_p.add_argument("--app-id", help="App ID do Facebook (para gerar Page Token).")
    auth_p.add_argument("--app-secret", help="App Secret do Facebook.")
    auth_p.add_argument("--user-token", help="User Access Token temporário (EAA...) do Graph API Explorer.")
    auth_p.add_argument("--page-id", default="", help="ID da Página do Facebook (opcional).")
    auth_p.add_argument("--redirect-uri", default="", help="Redirect URI HTTPS cadastrada no app TikTok.")
    auth_p.add_argument("--inbox-only", action="store_true", help="Solicita apenas video.upload no TikTok (sem Direct Post).")

    disc_p = sub.add_parser(
        "discover",
        help="Busca automaticamente vídeos e lives brasileiros de games no YouTube e Twitch.",
    )
    disc_p.add_argument(
        "--source",
        nargs="+",
        default=["youtube", "twitch"],
        choices=["youtube", "twitch"],
        help="Fontes de busca (padrão: youtube twitch).",
    )
    disc_p.add_argument(
        "--query",
        nargs="+",
        help="Termos customizados para busca no YouTube (opcional).",
    )
    disc_p.add_argument("--limit", type=int, default=15, help="Máximo de candidatos listados.")
    disc_p.add_argument(
        "--process-top",
        type=int,
        default=0,
        help="Processa automaticamente os N melhores candidatos encontrados (ex: --process-top 1).",
    )
    disc_p.add_argument("--platforms", nargs="+", help="Plataformas de publicação.")
    disc_p.add_argument("--publish-live", action="store_true")

    args = parser.parse_args()
    cfg = load_config()
    db = Database(cfg.db_path)

    if args.command == "doctor":
        cmd_doctor(cfg, db)

    elif args.command == "setup-tools":
        exe = ensure_twitch_downloader_cli(cfg.base_dir / "tools", auto_download=True)
        print(f"TwitchDownloaderCLI: {exe}")

    elif args.command == "demo":
        cmd_demo(cfg, db, publish_live=args.publish_live)

    elif args.command == "process-video":
        chat_msgs = None
        if args.chat_json:
            chat_msgs = json.loads(Path(args.chat_json).read_text(encoding="utf-8"))
        res = run_video_pipeline(
            cfg=cfg,
            db=db,
            video_path=Path(args.path),
            streamer=args.streamer,
            game=args.game,
            chat_messages=chat_msgs,
            platforms=args.platforms,
            dry_run=not args.publish_live,
        )
        print(json.dumps(res, indent=2, ensure_ascii=False))

    elif args.command in ("process-url", "process-twitch-url"):
        creator_label = args.streamer or "creator"
        stem = f"{creator_label.lower().replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        media = download_media(
            args.url,
            cfg.raw_clips_dir,
            stem,
            section=args.section,
            max_height=args.max_height,
            timeout=args.timeout if args.timeout > 0 else None,
        )
        streamer_name = args.streamer or media.creator_name or "Creator"
        chat_msgs = None
        if not args.no_chat:
            chat_msgs = download_vod_chat(
                args.url,
                section=args.section,
                cache_path=cfg.raw_clips_dir / f"{stem}_chat.json",
                tools_dir=cfg.base_dir / "tools",
            )
        res = run_video_pipeline(
            cfg=cfg,
            db=db,
            video_path=media.video_path,
            streamer=streamer_name,
            game=args.game,
            chat_messages=chat_msgs,
            heatmap=media.heatmap,
            platforms=args.platforms,
            dry_run=not args.publish_live,
            source_url=media.creator_url or args.url,
            source_platform=media.platform,
        )
        print(json.dumps(res, indent=2, ensure_ascii=False))

    elif args.command == "monitor":
        monitor = TwitchMonitor(cfg, db)
        if args.eventsub:
            asyncio.run(monitor.listen_eventsub())
        else:
            status = monitor.poll_once()
            print(json.dumps(status, indent=2, ensure_ascii=False))

    elif args.command == "publish":
        scheduler = MultiPlatformScheduler(cfg, db)
        results = scheduler.publish_content(
            content_id=args.content_id,
            platforms=args.platforms,
            dry_run=not args.publish_live,
        )
        print(json.dumps([r.__dict__ for r in results], indent=2, ensure_ascii=False))

    elif args.command == "schedule":
        scheduler = MultiPlatformScheduler(cfg, db)
        if args.content_id:
            queued = scheduler.schedule_content(
                content_id=args.content_id,
                platforms=args.platforms,
                immediate=args.immediate,
            )
        elif args.all_approved:
            queued = scheduler.schedule_all_approved(
                platforms=args.platforms,
                immediate=args.immediate,
            )
        else:
            raise SystemExit("Informe --content-id <ID> ou --all-approved.")
        print(json.dumps(queued, indent=2, ensure_ascii=False))

    elif args.command == "worker":
        scheduler = MultiPlatformScheduler(cfg, db)
        finder = BrazilianGamingFinder(cfg, db) if args.auto_discover else None
        logger.info(
            "Iniciando worker de postagens (loop=%s, publish_live=%s, auto_discover=%s)...",
            args.loop,
            args.publish_live,
            args.auto_discover,
        )
        while True:
            if finder is not None:
                cands = finder.discover_all(limit=5, save_to_db=True)
                processable = [c for c in cands if c.content_kind in ("video", "vod", "clip")]
                if processable:
                    cand = processable[0]
                    try:
                        db.update_candidate_status(cand.url, "processing")
                        stem = f"auto_{cand.platform}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                        media = download_media(
                            cand.url,
                            cfg.raw_clips_dir,
                            stem,
                            section=cand.suggested_section,
                            max_height=720,
                        )
                        chat_msgs = download_vod_chat(
                            cand.url,
                            section=cand.suggested_section,
                            cache_path=cfg.raw_clips_dir / f"{stem}_chat.json",
                            tools_dir=cfg.base_dir / "tools",
                        )
                        out = run_video_pipeline(
                            cfg=cfg,
                            db=db,
                            video_path=media.video_path,
                            streamer=cand.creator_name,
                            game=cand.game_name,
                            chat_messages=chat_msgs,
                            heatmap=media.heatmap,
                            dry_run=True,  # agenda via schedule_content abaixo
                            source_url=media.creator_url or cand.url,
                            source_platform=media.platform,
                        )
                        for item in out.get("processed", []):
                            if item.get("compliance_status") == "passed":
                                scheduler.schedule_content(int(item["content_id"]))
                        db.update_candidate_status(cand.url, "processed")
                    except Exception as exc:
                        db.update_candidate_status(cand.url, "failed")
                        logger.error("Worker auto-discover falhou para %s: %s", cand.url, exc)

            results = scheduler.run_due_publications(dry_run=not args.publish_live)
            print(json.dumps([r.__dict__ for r in results], indent=2, ensure_ascii=False))
            if not args.loop:
                break
            time.sleep(max(10, args.interval))

    elif args.command == "auth":
        creds_file = cfg.base_dir / "config" / "credentials.yaml"
        example_file = cfg.base_dir / "config" / "credentials.example.yaml"
        if args.action == "init":
            if creds_file.exists():
                print(f"[OK] {creds_file} já existe.")
            else:
                shutil.copy2(example_file, creds_file)
                print(f"[OK] Criado {creds_file}. Preencha suas chaves nele.")

        elif args.action == "status":
            scheduler = MultiPlatformScheduler(cfg, db)
            monitor = TwitchMonitor(cfg, db)
            print(f"credentials.yaml existe: {creds_file.exists()}")
            print(f"- twitch: {'OK' if monitor.client.is_configured else 'PENDENTE (client_id/client_secret)'}")
            for name, pub in scheduler.publishers.items():
                if name == "facebook" and pub.is_configured():
                    fb_check = pub.verify_connection()
                    if fb_check.get("valid") == "true":
                        print(f"- facebook: PRONTO (Página: {fb_check.get('name')} | id={fb_check.get('id')})")
                    else:
                        print(f"- facebook: INVÁLIDO ({fb_check.get('error')})")
                else:
                    print(f"- {name}: {'PRONTO' if pub.is_configured() else 'PENDENTE (preencher config/credentials.yaml)'}")

        elif args.action == "youtube":
            scheduler = MultiPlatformScheduler(cfg, db)
            yt = scheduler.publishers["youtube"]
            info = yt.authenticate_and_get_channel()
            print(json.dumps({"youtube_connected": info}, indent=2, ensure_ascii=False))

        elif args.action == "facebook":
            scheduler = MultiPlatformScheduler(cfg, db)
            fb = scheduler.publishers["facebook"]
            if args.app_id and args.app_secret and args.user_token:
                import yaml

                res = fb.exchange_long_lived_page_token(
                    app_id=args.app_id,
                    app_secret=args.app_secret,
                    user_short_token=args.user_token,
                    target_page_id=args.page_id,
                )
                creds_data = yaml.safe_load(creds_file.read_text(encoding="utf-8")) if creds_file.exists() else {}
                creds_data = creds_data or {}
                creds_data.setdefault("facebook", {})
                creds_data["facebook"]["page_id"] = res["page_id"]
                creds_data["facebook"]["page_access_token"] = res["page_access_token"]
                creds_file.write_text(yaml.safe_dump(creds_data, allow_unicode=True, sort_keys=False), encoding="utf-8")
                print(f"[OK] Page Access Token salvo em credentials.yaml para a página '{res['page_name']}' (id={res['page_id']}).")
            else:
                print(json.dumps({"facebook_check": fb.verify_connection()}, indent=2, ensure_ascii=False))

        elif args.action == "tiktok":
            scheduler = MultiPlatformScheduler(cfg, db)
            tt = scheduler.publishers["tiktok"]
            scopes = ["user.info.basic", "video.upload"] if args.inbox_only else ["user.info.basic", "video.upload", "video.publish"]
            info = tt.authenticate_interactive(redirect_uri=args.redirect_uri, scopes=scopes)
            print(json.dumps({"tiktok_connected": info}, indent=2, ensure_ascii=False))

    elif args.command == "discover":
        finder = BrazilianGamingFinder(cfg, db)
        candidates = finder.discover_all(
            platforms=args.source,
            queries=args.query,
            limit=args.limit,
            save_to_db=True,
        )
        print(
            json.dumps(
                [
                    {
                        "rank": i,
                        "platform": c.platform,
                        "kind": c.content_kind,
                        "viral_score": c.viral_score,
                        "creator": c.creator_name,
                        "game": c.game_name,
                        "views": c.view_count,
                        "suggested_section": c.suggested_section,
                        "reasons": c.reasons,
                        "title": c.title,
                        "url": c.url,
                    }
                    for i, c in enumerate(candidates, start=1)
                ],
                indent=2,
                ensure_ascii=False,
            )
        )

        if args.process_top > 0:
            processable = [c for c in candidates if c.content_kind in ("video", "vod", "clip")]
            processed_outputs = []
            for cand in processable[: args.process_top]:
                logger.info("Processando candidato viral: %s (%s)", cand.title, cand.url)
                db.update_candidate_status(cand.url, "processing")
                try:
                    stem = f"auto_{cand.platform}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                    media = download_media(
                        cand.url,
                        cfg.raw_clips_dir,
                        stem,
                        section=cand.suggested_section,
                        max_height=720,
                    )
                    chat_msgs = download_vod_chat(
                        cand.url,
                        section=cand.suggested_section,
                        cache_path=cfg.raw_clips_dir / f"{stem}_chat.json",
                        tools_dir=cfg.base_dir / "tools",
                    )
                    res = run_video_pipeline(
                        cfg=cfg,
                        db=db,
                        video_path=media.video_path,
                        streamer=cand.creator_name,
                        game=cand.game_name,
                        chat_messages=chat_msgs,
                        heatmap=media.heatmap,
                        platforms=args.platforms,
                        dry_run=not args.publish_live,
                        source_url=media.creator_url or cand.url,
                        source_platform=media.platform,
                    )
                    db.update_candidate_status(cand.url, "processed")
                    processed_outputs.append({"url": cand.url, "result": res})
                except Exception as exc:
                    db.update_candidate_status(cand.url, "failed")
                    logger.error("Falha ao processar %s: %s", cand.url, exc)

            if processed_outputs:
                print(json.dumps({"auto_processed": processed_outputs}, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
